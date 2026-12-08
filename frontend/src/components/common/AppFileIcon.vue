<template>
  <div :class="['app-icon', `app-icon--${kind}`, { 'app-icon--fill': fill }]" :title="label" aria-hidden="true">
    <svg v-if="kind === 'ipa'" viewBox="-93 0 1000 1000" fill="currentColor">
      <path
        d="M788.1 340.9c-5.8 4.5-108.2 62.2-108.2 190.5 0 148.4 130.3 200.9 134.2 202.2-.6 3.2-20.7 71.9-68.7 141.9-42.8 61.6-87.5 123.1-155.5 123.1s-85.5-39.5-164-39.5c-76.5 0-103.7 40.8-165.9 40.8s-105.6-57-155.5-127C46.7 790.7 0 663 0 541.8c0-194.4 126.4-297.5 250.8-297.5 66.1 0 121.2 43.4 162.7 43.4 39.5 0 101.1-46 176.3-46 28.5 0 130.9 2.6 198.3 99.2zm-234-181.5c31.1-36.9 53.1-88.1 53.1-139.3 0-7.1-.6-14.3-1.9-20.1-50.6 1.9-110.8 33.7-147.1 75.8-28.5 32.4-55.1 83.6-55.1 135.5 0 7.8 1.3 15.6 1.9 18.1 3.2.6 8.4 1.3 13.6 1.3 45.4 0 102.5-30.4 135.5-71.3z"
      />
    </svg>

    <svg v-else-if="kind === 'rpm'" viewBox="-24 0 281 281" fill="currentColor">
      <path
        fill-rule="evenodd"
        clip-rule="evenodd"
        d="M116.5 0L129.362 22.2102L38.6101 178.787H46.9281L133.484 29.3265L146.453 51.721L72.8664 178.787H81.0724L150.556 58.8059L163.525 81.2004L95.0485 199.443L99.143 206.513L167.619 88.2706L180.589 110.665L112.112 228.907L116.206 235.977L184.683 117.735L197.652 140.129L175.265 178.787H183.453L201.746 147.199L214.715 169.594L209.392 178.787H220.039L233 201.167H162.574L116.342 281L70.1091 201.167L0 201.167L116.5 0Z"
      />
    </svg>

    <svg v-else-if="kind === 'apk'" viewBox="-172.5 -70 345 345" fill="currentColor">
      <g stroke="var(--tile)" stroke-width="14.4">
        <ellipse cy="41" rx="91" ry="84" />
        <rect rx="22" width="182" height="182" x="-91" y="20" />
      </g>
      <g v-for="s in [-1, 1]" :key="s" :transform="`scale(${s},1)`" stroke="var(--tile)" stroke-width="7.2">
        <rect rx="6.5" transform="rotate(29)" width="13" height="86" x="14" y="-86" />
        <rect rx="24" width="48" height="133" x="-143" y="41" />
        <rect rx="24" width="48" height="133" x="-58" y="138" />
      </g>
      <ellipse cy="41" rx="91" ry="84" />
      <rect rx="22" width="182" height="182" x="-91" y="20" />
      <g stroke="var(--tile)" stroke-width="7.2" fill="var(--tile)">
        <path d="m-95 44.5h190" />
        <circle cx="-42" r="4" />
        <circle cx="42" r="4" />
      </g>
    </svg>

    <svg v-else-if="kind === 'source'" viewBox="0 0 24 24">
      <path fill="currentColor" d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
      <g fill="none" stroke="var(--tile)" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
        <path d="M9.5 11 7 13.5 9.5 16" />
        <path d="M14.5 11 17 13.5 14.5 16" />
        <path d="M13 10.5 11 16.5" />
      </g>
    </svg>

    <span v-else class="app-icon__letter">{{ letter }}</span>
  </div>
</template>

<script>
const FILE_TYPE_TO_KIND = {
  apk: 'apk',
  ipa: 'ipa',
  rpm: 'rpm',
  zip: 'source',
};

const LABELS = {
  apk: 'Android (APK)',
  ipa: 'iOS (IPA)',
  rpm: 'RPM',
  source: 'Source code (ZIP)',
};

export default {
  name: 'AppFileIcon',
  props: {
    name: { type: String, default: '' },
    fileType: { type: String, required: true },
    fill: { type: Boolean, default: false },
  },
  computed: {
    kind() {
      return FILE_TYPE_TO_KIND[(this.fileType || '').toLowerCase()] || 'unknown';
    },
    label() {
      return LABELS[this.kind] || '';
    },
    letter() {
      return (this.name || '?').charAt(0).toUpperCase();
    },
  },
};
</script>

<style scoped>
.app-icon {
  --tile: #e5e7eb;
  --glyph: #4b5563;
  width: 36px;
  height: 36px;
  flex: 0 0 36px;
  border-radius: 8px;
  margin-right: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--tile);
  color: var(--glyph);
  font-weight: 600;
}

.app-icon svg {
  width: 20px;
  height: 20px;
  display: block;
}

.app-icon--fill {
  width: auto;
  height: auto;
  flex: 0 0 auto;
  align-self: stretch;
  aspect-ratio: 1 / 1;
  min-height: 44px;
  max-height: 64px;
  margin-right: 0;
  border-radius: 12px;
}

.app-icon--fill svg {
  width: 52%;
  height: 52%;
}

.app-icon--fill .app-icon__letter {
  font-size: 1.75rem;
}

.app-icon--apk {
  --tile: #e6f4d7;
  --glyph: #5b8a1c;
}
.app-icon--ipa {
  --tile: #e5e7eb;
  --glyph: #1f2937;
}
.app-icon--rpm {
  --tile: #d9f2ee;
  --glyph: #0a7f78;
}
.app-icon--source {
  --tile: #fdebc8;
  --glyph: #b45309;
}
</style>
