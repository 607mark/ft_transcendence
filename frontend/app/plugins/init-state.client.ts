import { useUserStore } from '@/stores/user';

export default defineNuxtPlugin(() => {
    const store = useUserStore();
    store.setTokenRetrieveProfile()
/*    store.retrievePersistedData();
    store.fetchProfile();
    */
})