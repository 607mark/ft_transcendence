import type { StringOrVNode } from "@nuxt/ui";

type ToastApi = {
  add: (options: { title: string; description: StringOrVNode }) => void
}

export default async function toastedFetch(
    path: string,
    options: RequestInit,
    asyncOnSuccess: Function,
    asyncOnFail : Function | null = null,
    asyncFinally : Function | null = null,
    failTitle : string = "Request fail",
    toast?: ToastApi
)
{
    try {
        const response = await fetch(path, options);
        if (response.ok)
            return await asyncOnSuccess(response);
        else
        {
            if (asyncOnFail)
            {
                const toastTexts = await asyncOnFail(response);
                if (toast && toastTexts.length)
                    toastTexts.forEach((element : StringOrVNode) => {
                        toast.add({
                            title: failTitle,
                            description: element
                        });
                    });
                else if (toast)
                    toast.add({
                        title: failTitle,
                        description: "Couldn't complete the request"
                    })
            }
            else if (toast)
                toast.add({
                    title: failTitle,
                    description: "Couldn't complete the request"
                })
    }
    } catch (err)
    {
        if (toast) {
            toast.add({
                title: failTitle,
                description: "Couldn't process the request"
            });
        }
    }
    if (asyncFinally)
        await asyncFinally();
}
