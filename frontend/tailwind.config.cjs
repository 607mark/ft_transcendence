module.exports = {
  content: [
    './components/**/*.{vue,js,ts}',
    './layouts/**/*.{vue,js,ts}',
    './pages/**/*.{vue,js,ts}',
    './composables/**/*.{js,ts}',
    './plugins/**/*.{js,ts}',
    './app.vue'
  ],
  theme: {
    extend: {
      colors: {
        'muted': 'rgba(0,0,0,0.5)'
      },
      maxWidth: {
        '1280': '1280px'
      }
    }
  },
  plugins: []
}
