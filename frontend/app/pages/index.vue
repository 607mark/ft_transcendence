<script setup lang="ts">
import BackendHealth from '~/components/BackendHealth.vue'
const { data: page } = await useAsyncData('index', () => queryCollection('index').first())

const title = page.value?.seo?.title || page.value?.title
const description = page.value?.seo?.description || page.value?.description

useSeoMeta({
  titleTemplate: '',
  title,
  ogTitle: title,
  description,
  ogDescription: description
})
</script>

<template>
  <div v-if="page">
    <UPageHero
      :title="page.title"
      :description="page.description"
      :links="page.hero.links"
    >
      <template #top>
        <HeroBackground />
      </template>

      <template #title>
        <MDC
          :value="page.title"
          unwrap="p"
        />
      </template>
      <!--<BackendHealth style="justify-self: center; max-width: 300px;"/>-->
      <!-- <PromotionalVideo /> -->
    </UPageHero>
    <!-- <UPageSection
      v-for="(section, index) in page.sections"
      :key="index"
      :title="section.title"
      :description="section.description"
      :orientation="section.orientation"
      :reverse="section.reverse"
      :features="section.features"
    >
      <ImagePlaceholder />
    </UPageSection> -->

    <!-- features grid, testimonials, and CTA sections commented out
    <UPageSection :title="page.features.title" :description="page.features.description">
      ...
    </UPageSection>
    <UPageSection id="testimonials" ...> ... </UPageSection>
    <USeparator />
    <UPageCTA ... />-->
  </div>
</template>
