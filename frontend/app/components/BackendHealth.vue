<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

const status = ref<'connecting' | 'ok' | 'down'>('connecting')

const label = computed(() => {
    if (status.value === 'ok') {
        return 'Backend healthy'
    }

    if (status.value === 'down') {
        return 'Backend down'
    }

    return 'Checking backend'
})

const dotClass = computed(() => {
    if (status.value === 'ok') {
        return 'bg-emerald-500'
    }

    if (status.value === 'down') {
        return 'bg-red-500'
    }

    return 'bg-amber-400'
})

onMounted(async () => {
    try {
        const response = await fetch('/api/health')
        const data = await response.json()
        status.value = response.ok && data?.status === 'ok' ? 'ok' : 'down'
    } catch {
        status.value = 'down'
    }
})
</script>

<template>
    <div class="inline-flex items-center gap-2 whitespace-nowrap text-sm text-muted" role="status" aria-live="polite">
        <span class="h-2.5 w-2.5 rounded-full" :class="dotClass" />
        <span>{{ label }}</span>
    </div>
</template>