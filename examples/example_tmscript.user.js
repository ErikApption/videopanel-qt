// ==UserScript==
// @name         Example: outline page
// @description  Develop in Tampermonkey first, then reference from layout.yaml with TMScript
// @match        https://*/*
// @run-at       document-idle
// @grant        GM_addStyle
// ==/UserScript==

GM_addStyle("body { outline: 4px solid orange; }");
console.log("Example TMScript running on", location.href);
