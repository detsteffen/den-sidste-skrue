// Tells the IndexNow search engines (Bing, which ChatGPT and Copilot also
// search with, plus Yandex, Seznam and Naver) about every URL in the sitemap.
// Google does not take part; it reads the sitemap submitted in Search
// Console. Run after a deploy that adds or changes pages:
//   node deploy/indexnow.mjs
// The key is public by design: public/<KEY>.txt proves the site is ours.

const KEY = 'd85e3dfc91570385ca5b0b41e51da6b6';
const HOST = 'densidsteskrue.dk';

const sitemap = await (await fetch(`https://${HOST}/sitemap.xml`)).text();
const urlList = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((match) => match[1]);
const response = await fetch('https://api.indexnow.org/indexnow', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json; charset=utf-8' },
  body: JSON.stringify({ host: HOST, key: KEY, keyLocation: `https://${HOST}/${KEY}.txt`, urlList }),
});
console.log(`${urlList.length} URLs sent, IndexNow answered ${response.status} ${response.statusText}`);
