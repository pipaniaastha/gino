// Shows push alerts. The text comes from infra/analyze/push.py. Nothing is cached here.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("push", (event) => {
  const { title, body } = event.data.json();
  event.waitUntil(self.registration.showNotification(title, {
    body, icon: "icon-192.png", badge: "badge-96.png", requireInteraction: true,
    vibrate: [300, 150, 300, 150, 300],
  }));
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil((async () => {
    const pages = await self.clients.matchAll({ type: "window" });
    // Never replace an open page: someone may be recording in it.
    const family = pages.find((page) => new URL(page.url).hash.startsWith("#/family"));
    return family ? family.focus() : self.clients.openWindow("./#/family");
  })());
});
