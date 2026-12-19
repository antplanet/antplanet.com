/* 昆虫蚂蚁 Service Worker：首次访问后整站离线可用。
   仅缓存同源静态资源，不请求任何第三方地址。 */
var CACHE = 'antplanet.com-v1-6-4';
var ASSETS = ["index.html", "404.html", "assets/css/site.css", "assets/js/data.js", "assets/js/site.js", "assets/img/logo.svg", "assets/img/favicon.svg", "site.webmanifest", "taxonomy.html", "anatomy.html", "subfamilies.html", "society.html", "lifecycle.html", "behavior.html", "nests.html", "ecology.html", "species.html", "timeline.html", "observe.html", "glossary.html", "faq.html", "cite.html", "about.html", "assets/img/ant-anatomy.svg", "assets/img/caste-compare.svg", "assets/img/compare-ant-termite.svg", "assets/img/ecology-web.svg", "assets/img/evolution-timeline.svg", "assets/img/lifecycle.svg", "assets/img/nest-section.svg", "assets/img/og-cover.svg", "assets/img/pheromone-trail.svg", "assets/img/social-structure.svg", "assets/img/og-cover.png"];
self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(ASSETS); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;
  e.respondWith(caches.match(req).then(function (hit) {
    var net = fetch(req).then(function (res) {
      if (res && res.status === 200 && res.type === 'basic') {
        var copy = res.clone(); caches.open(CACHE).then(function (c) { c.put(req, copy); });
      }
      return res;
    }).catch(function () { return hit; });
    return hit || net;
  }));
});
