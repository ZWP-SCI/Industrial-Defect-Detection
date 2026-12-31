<template>
  <div class="heatmap-legend">
    <span class="legend-label">异常程度</span>
    <div class="legend-bar"></div>
    <div class="legend-marks">
      <span>低</span>
      <span>中</span>
      <span>高</span>
    </div>
  </div>
</template>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.heatmap-legend {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  margin-bottom: $gap-card;
  background: rgba(30, 35, 48, 0.6);
  border: 1px solid $border-panel;
  border-radius: 6px;
}

.legend-label {
  color: $text-secondary;
  font-size: 12px;
}

.legend-bar {
  flex: 1;
  max-width: 220px;
  height: 8px;
  border-radius: 4px;
  background: linear-gradient(
    90deg,
    #00004c,
    #0000b8,
    #0028ff,
    #00c8ff,
    #38ff90,
    #f0ff00,
    #ffb000,
    #ff3200,
    #b80000
  );
  box-shadow: 0 0 8px rgba(54, 207, 201, 0.2);
}

.legend-marks {
  display: flex;
  gap: 22px;
  color: $text-secondary;
  font-size: 12px;
}
</style>