const assert = require('node:assert/strict');
const endpoint = 'http://192.168.1.2:8765/test/add';
const source = require('fs').readFileSync('plugin.js','utf8').replace('__BRIDGE_URL__',endpoint);
let listener, sent, restored;
const context = {
    window: {},
    Lampa: {
        Listener: {follow(name, fn) { assert.equal(name,'torrent'); listener = fn; }},
        Controller: {enabled: () => ({name:'list'}), toggle(name) {restored=name;}},
        Noty: {show: assert.fail}
    },
    XMLHttpRequest: class {
        open(method,url) {assert.equal(method,'POST'); assert.equal(url,endpoint);}
        send(link) {sent=link;}
    }
};
require('vm').runInNewContext(source,context);
const menu = [];
const element = {MagnetUri:'magnet:?xt=urn:btih:'+'a'.repeat(40), Link:'https://example.org'};
listener({type:'onenter',element,menu});
assert.equal(menu.length,0);
listener({type:'onlong',element,menu});
assert.equal(menu.length,1);
assert.equal(sent,undefined);
menu[0].onSelect();
assert.equal(sent,element.MagnetUri);
assert.equal(restored,'list');
