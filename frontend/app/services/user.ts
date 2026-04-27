import toastedFetch from "~/utils/toastedFetch";
import { useUserStore } from "~/stores/user";


const signinSignUpSuccess = async (response : any, redirectTo : string = '/') =>{
        const store = useUserStore();
        // TODO: rework backend to respond with user and at least partial profile info
        const responseData = await response.json();
        store.signIn(responseData);
        const router = useRouter();
        router.push(redirectTo);
    }

export async function apiSignIn(formData : { email : string, password : string}, redirectTo : string = '/', toast?: { add: Function })
{
    const onFail = async (response : any) => {
        const returnable : string[] = [];
        const responseData = await response.json();
        const keys = Object.keys(responseData);
        keys.forEach((el)=>{
            const theKey = el;
            if (theKey)
                returnable.push(responseData[theKey]);
        })
        return returnable;
    }
    return toastedFetch("/api/v1/auth/login", {
        headers: {
            "Content-Type": "application/json",
        },
        method: "post",
        body: JSON.stringify(formData)
    }, (response: any) => signinSignUpSuccess(response, redirectTo), onFail, null, "Request fail", toast)
}
export async function apiSignUp(formData : { username: string, email : string, password : string }, redirectTo : string = '/', toast?: { add: Function })
{
    const onFail = async (response : any) => {
        const returnable : string[] = [];
        const responseData = await response.json();
        const keys = Object.keys(responseData);
        keys.forEach((el)=>{
            const theKey = el;
            if (theKey)
                returnable.push(responseData[theKey][0]);
        })
        return returnable;
    }
    return toastedFetch("/api/v1/auth/signup", {
        headers: {
            "Content-Type": "application/json",
        },
        method: "post",
        body: JSON.stringify(formData)
    }, (response: any) => signinSignUpSuccess(response, redirectTo), onFail, null, "Signup failed", toast)
}

export async function apiProfileSetData(formData : { email : string, password : string})
{
    const store = useUserStore();
    const onSuccess = () => {

    }
    const onFail = async (response : any) => {
        const returnable : string[] = [];
        const responseData = await response.json();
        const keys = Object.keys(responseData);
        keys.forEach((el)=>{
            const theKey = el;
            if (theKey)
                returnable.push(responseData[theKey][0]);
        })
        return returnable;
    }
    return toastedFetch("/api/v1/profile/me", {
        headers: {
            "Content-Type": "application/json",
            "Authorization": `TOKEN ${store.getToken}`,
        },
        method: "PATCH",
        body: JSON.stringify(formData)
    }, onSuccess, onFail)
}


/* WIP */
/*
export async function apiProfileSetAvatar(formData : { email : string, password : string})
{
    const store = useUserStore();
    const onSuccess = () => {

    }
    const onFail = async (response : any) => {
        const returnable : string[] = [];
        const responseData = await response.json();
        const keys = Object.keys(responseData);
        keys.forEach((el)=>{
            const theKey = el;
            if (theKey)
                returnable.push(responseData[theKey][0]);
        })
        return returnable;
    }
    return toastedFetch("/api/v1/profile/me", {
        headers: {
            "Content-Type": "application/json",
            "Authorization": `TOKEN ${store.getToken}`,
        },
        method: "PATCH",
        body: JSON.stringify(formData)
    }, onSuccess, onFail)
}
*/
