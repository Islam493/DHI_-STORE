// لائحة الـ API تتولّد وحدها من src/app/api (cloudflare/build.mjs)
declare module "virtual:routes" {
  const routes: [RegExp, () => Promise<Record<string, unknown>>][];
  export default routes;
}
declare module "cloudflare:workers" {
  export const env: Record<string, unknown>;
}
