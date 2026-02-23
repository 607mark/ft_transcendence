// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2024-11-01',
  devtools: { enabled: true },
  
  modules: [
    '@nuxt/ui',
    '@nuxt/fonts'
  ],

  fonts: {
    families: [
      {
        name: 'Arimo',
        provider: 'google',
        weights: [400, 500, 600, 700],
        styles: ['normal', 'italic']
      }
    ]
  },

  css: ['~/assets/css/main.css'],

  postcss: {
    plugins: {
      '@tailwindcss/postcss': {},
      autoprefixer: {}
    }
  },

  typescript: {
    strict: true
  },

  devServer: {
    host: '0.0.0.0',
    port: 3000
  }
})
