import { supabase } from "./supabase";


export async function api(path: string, init: RequestInit = {}){
    const {data} = await supabase.auth.getSession()
    const token = data.session?.access_token
    const res = await fetch(`${import.meta.env.VITE_API_URL}${path}`, {
        ...init,
        headers :{ ...init.headers,
        Authorization: `Bearer ${token}`
        },
    })

    if (!res.ok) throw new Error(`${res.status} ${await res.text()}`)
    return res.json()
}