<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'

interface Position {
  id: number
  symbol: string
  side: string
  size: string
  entry_price: string
  leverage: number
  unrealized_pnl: string
}

interface Trader {
  id: number
  platform: string
  name: string
  enabled: boolean
  positions: Position[]
}

interface PositionChange {
  trader_name: string
  platform: string
  symbol: string
  side: string
  change_type: string
  new_size?: string
  old_size?: string
  price: string
  pnl?: string
}

const traders = ref<Trader[]>([])
const changes = ref<PositionChange[]>([])
let ws: WebSocket | null = null

async function fetchTraders() {
  const res = await fetch('/api/traders')
  traders.value = await res.json()
}

function connectWebSocket() {
  ws = new WebSocket(`ws://${window.location.host}/ws`)

  ws.onmessage = (event) => {
    const change = JSON.parse(event.data)
    changes.value.unshift(change)
    if (changes.value.length > 50) {
      changes.value.pop()
    }
    fetchTraders()
  }

  ws.onclose = () => {
    setTimeout(connectWebSocket, 3000)
  }
}

onMounted(() => {
  fetchTraders()
  connectWebSocket()
})

onUnmounted(() => {
  ws?.close()
})

function getSideEmoji(side: string) {
  return side === 'long' ? '🟩' : '🟥'
}

function getChangeTypeLabel(type: string) {
  const labels: Record<string, string> = {
    open: '🟢 开仓',
    close: '🔴 平仓',
    increase: '📈 加仓',
    decrease: '📉 减仓'
  }
  return labels[type] || type
}
</script>

<template>
  <div class="container">
    <header>
      <h1>Trader Monitor</h1>
    </header>

    <section class="traders">
      <h2>监控中的交易员</h2>
      <div v-if="traders.length === 0" class="empty">暂无交易员</div>
      <div v-for="trader in traders" :key="trader.id" class="trader-card">
        <div class="trader-header">
          <span class="status" :class="{ enabled: trader.enabled }">●</span>
          <strong>{{ trader.name }}</strong>
          <span class="platform">{{ trader.platform.toUpperCase() }}</span>
        </div>
        <div class="positions">
          <div v-if="trader.positions.length === 0" class="no-position">暂无持仓</div>
          <div v-for="pos in trader.positions" :key="pos.id" class="position">
            <span>{{ pos.symbol }}</span>
            <span>{{ getSideEmoji(pos.side) }} {{ pos.side.toUpperCase() }}</span>
            <span>{{ pos.leverage }}x</span>
            <span :class="{ profit: Number(pos.unrealized_pnl) >= 0, loss: Number(pos.unrealized_pnl) < 0 }">
              ${{ pos.unrealized_pnl }}
            </span>
          </div>
        </div>
      </div>
    </section>

    <section class="changes">
      <h2>最近变动</h2>
      <div v-if="changes.length === 0" class="empty">暂无变动</div>
      <div v-for="(change, idx) in changes" :key="idx" class="change-item">
        <span class="change-type">{{ getChangeTypeLabel(change.change_type) }}</span>
        <span>{{ change.trader_name }}</span>
        <span>{{ change.symbol }}</span>
        <span v-if="change.pnl" :class="{ profit: Number(change.pnl) >= 0, loss: Number(change.pnl) < 0 }">
          ${{ change.pnl }}
        </span>
      </div>
    </section>
  </div>
</template>

<style>
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: #1a1a2e;
  color: #eee;
  min-height: 100vh;
}

.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}

header h1 {
  margin-bottom: 24px;
}

section {
  margin-bottom: 32px;
}

h2 {
  margin-bottom: 16px;
  font-size: 1.2rem;
}

.empty {
  color: #888;
  padding: 20px;
  text-align: center;
}

.trader-card {
  background: #16213e;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 12px;
}

.trader-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.status {
  color: #888;
}
.status.enabled {
  color: #4ade80;
}

.platform {
  background: #0f3460;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.8rem;
}

.positions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.position, .no-position {
  display: flex;
  gap: 16px;
  padding: 8px 12px;
  background: #0f3460;
  border-radius: 4px;
}

.no-position {
  color: #888;
}

.profit { color: #4ade80; }
.loss { color: #f87171; }

.changes {
  background: #16213e;
  border-radius: 8px;
  padding: 16px;
}

.change-item {
  display: flex;
  gap: 16px;
  padding: 8px 0;
  border-bottom: 1px solid #0f3460;
}

.change-item:last-child {
  border-bottom: none;
}

.change-type {
  min-width: 80px;
}
</style>
