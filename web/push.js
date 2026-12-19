// Web push for the family screen: alerts that arrive even when GINO is closed.
import { getPushKey, savePush } from "./api.js";
import { store } from "./ui.js";

const supported = () => "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
const isApplePhone = () => /iPhone|iPad|iPod/.test(navigator.userAgent)
  || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);

export const homeScreenApp = () => navigator.standalone === true;
/** iPhones only allow push for a web app on the Home Screen. */
export const needsHomeScreen = () => isApplePhone() && !homeScreenApp();

const bytes = (base64url) =>
  Uint8Array.from(atob(base64url.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
const same = (a, b) => a.length === b.length && a.every((value, i) => value === b[i]);

/** "on", "off", "denied", "iphone" or "unsupported", for this family on this phone. */
export async function currentState(family) {
  if (needsHomeScreen()) return "iphone";
  if (!supported()) return "unsupported";
  if (Notification.permission === "denied") return "denied";
  if (Notification.permission !== "granted" || store.get("pushFamily", null) !== family) return "off";
  try {
    const registration = await navigator.serviceWorker.getRegistration();
    const subscription = await registration?.pushManager.getSubscription();
    if (!subscription) return "off";
    await savePush(subscription.toJSON(), family); // in case the server has lost it
    return "on";
  } catch {
    return "off"; // better to ask again than to promise alerts that may not come
  }
}

/** Call from a tap. Returns the new state, and throws if the phone could not be subscribed. */
export async function turnOn(family) {
  // First, while the tap still counts: Safari refuses to ask after a network request.
  const permission = await Notification.requestPermission();
  if (permission !== "granted") return permission === "denied" ? "denied" : "off";
  await navigator.serviceWorker.register("sw.js");
  const { pushManager } = await navigator.serviceWorker.ready;
  const key = bytes((await getPushKey()).publicKey);
  let subscription = await pushManager.getSubscription();
  const oldKey = subscription?.options.applicationServerKey;
  if (subscription && !(oldKey && same(new Uint8Array(oldKey), key))) {
    await subscription.unsubscribe(); // made for another server key: pushes to it would be refused
    subscription = null;
  }
  subscription ??= await pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: key });
  await savePush(subscription.toJSON(), family);
  store.set("pushFamily", family);
  return "on";
}
