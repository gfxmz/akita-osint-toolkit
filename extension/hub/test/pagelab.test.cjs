// Test PageLab: collectPage z build/background.js uruchamiane w jsdom (sprawdza też samowystarczalność po serializacji).
const fs = require("fs"); const assert = require("assert"); const { JSDOM } = require("jsdom");
const src = fs.readFileSync(__dirname + "/../build/background.js", "utf8");
const m = src.match(/function collectPage\(\) \{[\s\S]*?\n  \}\n/); assert.ok(m, "brak collectPage w build/background.js");
const html = `<!doctype html><html lang="pl"><head><title>Test</title><meta name="description" content="Opis">
<meta name="google-site-verification" content="abcDEF1234567890abcdef123456">
<script src="https://www.googletagmanager.com/gtag/js?id=G-ABC1234XYZ"></script><script src="https://mc.yandex.ru/metrika/tag.js"></script>
<script>gtag('config','UA-12345678-1'); fbq('init','123456789012345'); ym(98765432,'init');</script></head><body>
<a href="/o-nas">O nas</a><a href="https://t.me/kanal_test">Telegram</a><a href="https://facebook.com/stronatest">FB</a><a href="https://twitter.com/intent/tweet">share</a>
<a href="https://rt.com/news">RT</a><a href="https://rt.com/x">RT2</a><a href="mailto:redakcja@portal.pl">mail</a>
<p>Kontakt: biuro@portal.pl, tel. +48 601 234 567, NIP: 526-025-02-74, KRS 0000028860</p>
<form action="/login" method="post"><input name="user"><input type="password" name="p"></form></body></html>`;
const dom = new JSDOM(html, { url: "https://www.portal.pl/artykul", runScripts: "outside-only" });
const r = dom.window.eval("(" + m[0] + ")")();
const has = (arr, pred, msg) => assert.ok(arr.some(pred), msg);
has(r.ids, (x) => x[1] === "UA-12345678-1", "UA"); has(r.ids, (x) => x[1] === "G-ABC1234XYZ", "GA4");
has(r.ids, (x) => x[1] === "123456789012345", "Meta Pixel"); has(r.ids, (x) => x[1] === "98765432", "Yandex");
has(r.trackers, (x) => x[0] === "Yandex Metrika", "tracker Yandex");
has(r.social, (x) => x[1] === "https://t.me/kanal_test", "Telegram"); assert.ok(!r.social.some((x) => /intent/.test(x[1])), "intent nie jest profilem");
has(r.contacts, (x) => x[1] === "biuro@portal.pl", "e-mail z tekstu"); has(r.contacts, (x) => x[1] === "redakcja@portal.pl", "mailto");
has(r.contacts, (x) => x[1] === "+48 601 234 567", "telefon"); has(r.contacts, (x) => /NIP/.test(x[1]), "NIP");
assert.strictEqual(JSON.stringify(r.external[0]), JSON.stringify(["rt.com", 2])); assert.strictEqual(r.forms[0][2], "user, HASŁO");
console.log("PageLab: OK (" + r.ids.length + " ID, " + r.contacts.length + " kontaktów, " + r.external.length + " domen)");
