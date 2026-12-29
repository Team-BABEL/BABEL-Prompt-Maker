
const root=document.documentElement, langButton=document.querySelector('#language'), themeButton=document.querySelector('#theme');
let lang=localStorage.getItem('babel-lang') || 'ko';
let theme=localStorage.getItem('babel-theme') || (matchMedia('(prefers-color-scheme: light)').matches?'light':'dark');
function render(){root.dataset.theme=theme;root.lang=lang;document.querySelectorAll('[data-en]').forEach(el=>el.textContent=el.dataset[lang]);document.querySelector('.story-en').hidden=lang!=='en';document.querySelector('.story-ko').hidden=lang!=='ko';langButton.textContent=lang==='en'?'한국어':'English';themeButton.textContent=theme==='dark'?'☀':'◐';document.querySelectorAll('.doc-philosophy,.doc-roadmap,.doc-contributing,.doc-changelog,.doc-readme,.doc-guide,.doc-history').forEach(el=>{el.href=el.href.replace(/(PHILOSOPHY|ROADMAP|CONTRIBUTING|CHANGELOG|README|USER_GUIDE|HISTORY)(\.en)?\.md/, '$1'+(lang==='en'?'.en':'')+'.md')})}
langButton.addEventListener('click',()=>{lang=lang==='en'?'ko':'en';localStorage.setItem('babel-lang',lang);render()});themeButton.addEventListener('click',()=>{theme=theme==='dark'?'light':'dark';localStorage.setItem('babel-theme',theme);render()});render();
