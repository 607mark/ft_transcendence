//import { avatar } from '#build/ui'
import { defineStore } from 'pinia';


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
      is_staff: false,
      profile: {
        display_name: "",
        bio: "",
        //avatar: {},
        avatarUrl: "",
        //last_seen_at: ""
      }
    }
  }),
  getters: {
    isLoggedIn: (state) => state.user.id != -1,
    getUsername: (state) => state.user.username,
    getEmail: (state) => state.user.email,
    getIsStaff: (state) => state.user.is_staff,
    getUser: (state) => state.user,
    getToken: (state) => state.token
  },    
  actions: {
    clearSession()
    {
      this.$reset();
      this.clearPersistedData();
    },
    async retrievePersistedData()
    {
      const persistedUserId = localStorage.getItem("user_id")
      const parsedUserId = persistedUserId === null ? NaN : Number(persistedUserId)
      this.token = localStorage.getItem("user_token") ?? ""
      this.user.username = localStorage.getItem("user_username") ?? ""
      this.user.email = localStorage.getItem("user_email") ?? ""
      this.user.id = Number.isFinite(parsedUserId) ? parsedUserId : -1
      this.user.is_staff = localStorage.getItem("user_is_staff") === "true"
      this.user.profile.display_name = localStorage.getItem("user_profile_display_name") ?? ""
      this.user.profile.bio = localStorage.getItem("user_profile_bio") ?? ""
      this.user.profile.avatarUrl = localStorage.getItem("user_profile_avatarUrl") ?? ""

    },
    setAvatarUrl(url : string) {
      this.user.profile.avatarUrl = url;
      localStorage.setItem("user_profile_avatarUrl", this.user.profile.avatarUrl ?? "")
    },
    persistData()
    {
      localStorage.setItem("user_token", this.token ?? "");
      localStorage.setItem("user_username", this.user.username ?? "")
      localStorage.setItem("user_email", this.user.email ?? "")
      localStorage.setItem("user_id", (this.user.id ?? -1 ) + "")
      localStorage.setItem("user_is_staff", String(this.user.is_staff ?? false))
      localStorage.setItem("user_profile_display_name", this.user.profile.display_name ?? "")
      localStorage.setItem("user_profile_bio", this.user.profile.bio ?? "")
      localStorage.setItem("user_profile_avatarUrl", this.user.profile.avatarUrl ?? "")
    },
    clearPersistedData()
    {
      localStorage.removeItem("user_token");
      localStorage.removeItem("user_username")
      localStorage.removeItem("user_email")
      localStorage.removeItem("user_id")
      localStorage.removeItem("user_is_staff")
      localStorage.removeItem("user_profile_display_name")
      localStorage.removeItem("user_profile_bio")
      localStorage.removeItem("user_profile_avatarUrl")
    },
    async setTokenRetrieveProfile()
    {
      const token = localStorage.getItem("user_token")
      if (!token || token.length === 0) {
        this.clearSession();
        return false;
      }

      this.token = token;
      return await this.fetchProfile();
    },
    signIn({token, user: {username, email, id, is_staff}} : {token: string, user: {username: string, email: string, id: number, is_staff: boolean}}) {
      this.token = token;
      localStorage.setItem("user_token", token);
      this.user.username = username;
      this.user.email = email;
      this.user.id = id;
      this.user.is_staff = is_staff;
      localStorage.setItem("user_is_staff", String(is_staff));
      void this.fetchProfile();
    },
    async signOut(redirectFn: Function)
    {
      const token = this.token
      try {
        if (token) {
          await fetch("/api/v1/auth/logout", {
            method: "POST",
            headers: {
              "Authorization": `TOKEN ${token}`,
              "Content-Type": "application/json"
            },
          })
        }
      }
      catch (err)
      {
        //console.log("error", err);
      }
      finally {
        this.clearSession()
        redirectFn('/');
      }
    },
    async fetchProfile()
    {
      if (!this.token) {
        this.clearSession();
        return false;
      }

      try {
        const response = await fetch("/api/v1/profile/me", {
          headers: {
            "Authorization": `TOKEN ${this.token}`,
            "Content-Type": "application/json"
          },
        });

        if (response.status === 401 || response.status === 403) {
          this.clearSession();
          //console.log("fetch profile unauthorized, cleared local auth state", response.status);
          return false;
        }

        if (!response.ok) {
          //console.log("fetch profile failed", response.status);
          return false;
        }

        const dataJson = await response.json();
        //console.log("data on fetch profile", dataJson);
        this.user.profile.display_name = dataJson.profile.display_name ?? "";
        this.user.profile.bio = dataJson.profile.bio ?? "";
        this.user.profile.avatarUrl = dataJson.profile.avatar_url ?? "";
        this.user.username = dataJson.username ?? "";
        this.user.email = dataJson.email ?? "";
        this.user.id = dataJson.id ?? -1;
        this.user.is_staff = Boolean(dataJson.is_staff);
        this.persistData();
        return true;
      }
      catch (err)
      {
        //console.log("error", err);
        return false;
      }
    },
    async pingPresence()
    {
      if (!this.token) {
        return
      }

      try {
        const response = await fetch("/api/v1/presence/ping", {
          method: "POST",
          headers: {
            "Authorization": `TOKEN ${this.token}`,
          },
        })
        if (response.ok) {
          return
        }
        if (response.status === 401 || response.status === 403) {
          this.clearSession()
          //console.log("presence ping unauthorized, cleared local auth state", response.status)
          return
        }
        //console.log("presence ping failed", response.status)
      }
      catch (err)
      {
        //console.log("presence ping error", err)
      }
    }
    /*
    saveUser({token, username, email, id} : {token: string, username: string, email: string, id: number}) {
      this.token = token;
      this.user.username = username;
      this.user.email = email;
     // this.user.profile.avatar = avatar;
      //this.user.profile.avatarUrl = avatarUrl;
      this.user.id = id;
    },
    */
  },
})

/*
 id, username, email

*/
