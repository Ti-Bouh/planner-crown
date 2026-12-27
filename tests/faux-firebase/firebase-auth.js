export const getAuth = () => ({});
export class GoogleAuthProvider {}
const sorti = () => { try { return localStorage.getItem("sorti") === "1"; } catch { return false; } };
export const onAuthStateChanged = (a, f) => { setTimeout(() => f(sorti() ? null : {email:window.__MAIL__ || "x@y.z"}), 0); return () => {}; };
export const signInWithPopup = async () => { localStorage.removeItem("sorti"); return {user:{email:window.__MAIL__ || "x@y.z"}}; };
export const signOut = async () => { localStorage.setItem("sorti", "1"); };
