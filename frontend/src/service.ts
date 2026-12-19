import { useQuery, QueryClient } from "@tanstack/react-query";
export type Obj = Record<string, any>;
export const cache = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
});
let token = "";
export function credential(s: string) {
  token = s;
  cache.clear();
}
export async function api(path: string, body?: Obj) {
  const r = await fetch("/api/v1/" + path, {
    method: body ? "POST" : "GET",
    signal: AbortSignal.timeout(60000),
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const x = await r.json();
  if (!r.ok) throw Error(x.message || "Request failed");
  return x;
}
export function useData(path: string) {
  return useQuery({
    queryKey: [path],
    queryFn: () => api(path),
    enabled: !!path,
  });
}
export function short(x: string) {
  return x?.slice(0, 8);
}
export function stamp(t: number) {
  return new Date(t * 1000).toLocaleString("en-GB", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}
export function download(name: string, data: any) {
  const blob = new Blob([
    typeof data === "string" ? data : JSON.stringify(data, null, 2),
  ]);
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
