//import { avatar } from '#build/ui'
import { defineStore } from 'pinia'

// You can name the return value of `defineStore()` anything you want,
// but it's best to use the name of the store and surround it with `use`
// and `Store` (e.g. `useUserStore`, `useCartStore`, `useProductStore`)
// the first argument is a unique id of the store across your application
export const useUserStore = defineStore('user', {
  state: () => ({token: "dsaadsasd", profile: { id: -1, username: "some name", email: "some email", avatar: {}, avatarUrl: ""  }}),
  getters: {
    isLoggedIn: (state) => state.profile.id != -1,
    getUsername: (state) => state.profile.username,
    getEmail: (state) => state.profile.email,
  },    
  actions: {
    saveUser({token, username, email, avatar, avatarUrl, id}) {
      this.token = token;
      this.profile.username = username;
      this.profile.email = email;
      this.profile.avatar = avatar;
      this.profile.avatarUrl = avatarUrl;
      this.profile.id = id;
    },
    /*TODO
        TODO: log out logic

     */
  },
})

/*
 id, username, email

*/