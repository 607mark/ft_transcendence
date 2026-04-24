import type { StringOrVNode } from "@nuxt/ui";

const toast = useAppToast()

export default async function toastedFetch(
    path: string,
    options: RequestInit,
    asyncOnSuccess: Function,
    asyncOnFail : Function | null = null,
    asyncFinally : Function | null = null,
    failTitle : string = "Request fail"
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
                if (toastTexts.length)
                    toastTexts.forEach((element : StringOrVNode) => {
                        toast.add({
                            title: failTitle,
                            description: element
                        });
                    });
                else
                    toast.add({
                        title: failTitle,
                        description: "Couldn't complete the request"
                    })
            }
            else
                toast.add({
                    title: failTitle,
                    description: "Couldn't complete the request"
                })
    }
    } catch (err)
    {
        toast.add({
            title: failTitle,
            description: "Coouldn't process the request"
        })
    }
    if (asyncFinally)
        await asyncFinally();
}