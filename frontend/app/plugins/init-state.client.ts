import { useUserStore } from '@/stores/user';

export default defineNuxtPlugin(() => {
    const store = useUserStore();
    void store.setTokenRetrieveProfile()
/*    store.retrievePersistedData();
    store.fetchProfile();
    */
})
