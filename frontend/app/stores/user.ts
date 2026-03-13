//import { avatar } from '#build/ui'
import { defineStore } from 'pinia'

// You can name the return value of `defineStore()` anything you want,
// but it's best to use the name of the store and surround it with `use`
// and `Store` (e.g. `useUserStore`, `useCartStore`, `useProductStore`)
// the first argument is a unique id of the store across your application
export const useUserStore = defineStore('user', {
  state: () => ({
    token: "",
    user: {
      id: -1,
      username: "",
      email: "",
      profile: {
        display_name: "",
        bio: "",
        //avatar: {},
        avatarUrl: "",
        last_seen_at: ""
      }
    }
  }),
  getters: {
    isLoggedIn: (state) => state.user.id != -1,
    getUsername: (state) => state.user.username,
    getEmail: (state) => state.user.email,
  },    
  actions: {
    signIn({token, user: {username, email, id}} : {token: string, user: {username: string, email: string, id: number}}) {
      this.token = token;
      this.user.username = username;
      this.user.email = email;
      this.user.id = id;
    },
    saveUser({token, username, email, id} : {token: string, username: string, email: string, id: number}) {
      this.token = token;
      this.user.username = username;
      this.user.email = email;
     // this.user.profile.avatar = avatar;
      //this.user.profile.avatarUrl = avatarUrl;
      this.user.id = id;
    },
  },
})

/*
 id, username, email

*/