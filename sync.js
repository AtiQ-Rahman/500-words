// Sign in with Google and keep the progress the same on every device (Firebase Auth + Firestore, free Spark plan).
// app.js loads this file only when the learner signs in (or was signed in before), so the app still opens offline
// and without it. Each learner's progress is one document, users/<uid>, as a JSON string; the Firestore rules let
// only that learner read or write it. The merging of two progresses happens in app.js (syncHooks.remote).
// The config below is public by design (every Firebase web app ships it); the rules are what keep the data private.
const V='12.19.0',CDN=`https://www.gstatic.com/firebasejs/${V}/`;
const[{initializeApp},A,F]=await Promise.all([import(CDN+'firebase-app.js'),import(CDN+'firebase-auth.js'),import(CDN+'firebase-firestore.js')]);
const app=initializeApp({
  apiKey:'AIzaSyDKg0Yiexxdqrz1alcn7Ghoj0wQ0XM7Omo',
  authDomain:'vocab-500.firebaseapp.com',
  projectId:'vocab-500',
  storageBucket:'vocab-500.firebasestorage.app',
  messagingSenderId:'310956378699',
  appId:'1:310956378699:web:cff264c19f8e1f5b8e9bce'
});
const auth=A.getAuth(app),db=F.getFirestore(app);
let H=null,ref=null,unsub=null;

// what went wrong, in plain words
function why(e){const c=(e&&e.code)||'';
  if(/popup-closed|cancelled-popup/.test(c))return'';
  if(/popup-blocked/.test(c))return'The browser blocked the sign-in window. Allow pop-ups for this site and try again.';
  if(/unauthorized-domain/.test(c))return'This web address is not allowed to sign in yet (Firebase → Authentication → Settings → Authorized domains).';
  if(/operation-not-allowed|configuration-not-found/.test(c))return'Google sign-in is not turned on in Firebase yet (Authentication → Sign-in method → Google).';
  if(/network/.test(c)||/unavailable/.test(c))return'No internet. Progress is kept on this device and syncs when you are back online.';
  if(/permission-denied/.test(c))return'The online database refused the progress. Check the Firestore rules.';
  if(/not-found|failed-precondition/.test(c))return'The online database is not set up yet (Firebase → Firestore Database → Create database).';
  return(e&&e.message)||'Something went wrong with the sync.'}

export function start(hooks){H=hooks;
  A.onAuthStateChanged(auth,u=>{if(unsub){unsub();unsub=null}ref=null;
    if(!u){H.user(null);return}
    H.user({name:u.displayName||'',email:u.email||'',photo:u.photoURL||''});
    ref=F.doc(db,'users',u.uid);
    // every change of the document, from this device or another; our own not-yet-saved writes are skipped
    unsub=F.onSnapshot(ref,d=>{if(d.metadata.hasPendingWrites)return;
      let r=null;try{r=d.exists()?JSON.parse(d.data().s):null}catch(e){}
      const out=H.remote(r);if(out)push(out)},e=>H.error(why(e)))})}

export async function signIn(){try{await A.signInWithPopup(auth,new A.GoogleAuthProvider())}catch(e){const m=why(e);if(m)H.error(m)}}
export async function signOut(){try{await A.signOut(auth)}catch(e){H.error(why(e))}}
export async function push(s){if(!ref)return;try{await F.setDoc(ref,{s,at:F.serverTimestamp()});H.saved()}catch(e){H.error(why(e))}}
