const CACHE='neuma-shell-v38';
const SHELL=['/','/neuma-music.html','/manifest.webmanifest','/icon.svg','/icon-192.png','/icon-512.png','/neuma-brand.jpg','/projection-soft-slate.jpg','/projection-soft-sand.jpg','/projection-soft-forest.jpg','/rv1909.json.gz'];
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(SHELL)).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{
 const url=new URL(event.request.url);
 if(url.pathname.startsWith('/api/')) return;
 if(event.request.method!=='GET') return;
 event.respondWith(fetch(event.request).then(response=>{
   if(response.ok&&url.origin===self.location.origin){const copy=response.clone();caches.open(CACHE).then(cache=>cache.put(event.request,copy));}
   return response;
 }).catch(()=>caches.match(event.request).then(cached=>cached||caches.match('/neuma-music.html'))));
});
self.addEventListener('push',event=>{
 let data={};try{data=event.data?event.data.json():{}}catch(e){data={body:event.data?.text()||''}}
 const title=data.title||'NEUMA';
 event.waitUntil(self.registration.showNotification(title,{body:data.body||'Tienes una nueva notificación.',icon:'/icon.svg',badge:'/icon.svg',data:{link:data.link||'inicio'},tag:data.tag||'neuma-'+(data.kind||'notification')}));
});
self.addEventListener('notificationclick',event=>{
 event.notification.close();
 const link=event.notification.data?.link||'inicio';
 const target=/^https:\/\//.test(link)?link:new URL('/?open='+encodeURIComponent(link),self.location.origin).href;
 event.waitUntil((async()=>{
  const windows=await clients.matchAll({type:'window',includeUncontrolled:true});
  for(const client of windows){if('focus' in client){if('navigate' in client)await client.navigate(target);return client.focus()}}
  return clients.openWindow(target);
 })());
});
