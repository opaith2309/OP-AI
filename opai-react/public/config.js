/* Runtime settings. Edit this file on the server after deploying; no rebuild needed.
   apiUrl: the public https URL of your OPAI backend, e.g. "https://api.yourdomain.com" (no trailing slash).
   Leave a value empty to use what was set at build time (.env). */
/* canonicalOrigin: the ONE official address of the site, e.g. "https://www.opai.live". A browser keeps a separate login for each
   address (www.opai.live, opai.live and *.vercel.app), so using more than one means logging in again on each. Set this and the
   others redirect to it automatically (www/bare twin included). redirectHosts: extra addresses to redirect, e.g. ["opai-final.vercel.app"].
   Leave canonicalOrigin empty to turn this off. */
window.OPAI_CONFIG = {
  canonicalOrigin: "",
  redirectHosts: [],
  apiUrl: "",
  supabaseUrl: "",
  supabaseKey: ""
};
