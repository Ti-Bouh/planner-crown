export const getAuth = () => ({});
export class GoogleAuthProvider {}
const moi = () => ({email:window.__MAIL__ || "x@y.z", getIdToken:async () => "essai"});
const sorti = () => { try { return localStorage.getItem("sorti") === "1"; } catch { return false; } };
export const onAuthStateChanged = (a, f) => { setTimeout(() => f(sorti() ? null : moi()), 0); return () => {}; };
export const signInWithPopup = async () => { localStorage.removeItem("sorti"); return {user:moi()}; };
export const signOut = async () => { localStorage.setItem("sorti", "1"); };
