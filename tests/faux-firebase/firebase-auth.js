export const getAuth = () => ({});
export class GoogleAuthProvider {}
export const onAuthStateChanged = (a, f) => { setTimeout(() => f({email:window.__MAIL__ || "x@y.z"}), 0); return () => {}; };
export const signInWithPopup = async () => ({user:{email:"x@y.z"}});
export const signOut = async () => {};
