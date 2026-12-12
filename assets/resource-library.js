/* Filter the static public library without sending queries anywhere. */
(function () {
  "use strict";
  const fold = s => s.normalize("NFKD").replace(/\p{M}/gu,"").toLocaleLowerCase("en").replace(/[^\p{L}\p{N}]+/gu," ").trim();
  function near(a,b) {
    if(a===b)return true;
    if(a.length<4||Math.abs(a.length-b.length)>1)return false;
    let k=0;
    while(a[k]===b[k]&&k<a.length&&k<b.length)k++;
    if(a.length>b.length)return a.slice(k+1)===b.slice(k);
    if(a.length<b.length)return a.slice(k)===b.slice(k+1);
    return a.slice(k+1)===b.slice(k+1)||(a[k]===b[k+1]&&a[k+1]===b[k]&&a.slice(k+2)===b.slice(k+2));
  }
  for (const lib of document.querySelectorAll("[data-resource-library]")) {
    const controls=lib.querySelector("[data-library-controls]");
    if (!controls) continue;
    controls.hidden=false;
    const term=controls.querySelector("[data-library-search]"), topic=controls.querySelector("[data-library-topic]");
    const filter=controls.querySelector("[data-library-filter]");
    const lyricsOnly=controls.querySelector("[data-library-lyrics-only]");
    const status=lib.querySelector("[data-library-count]"), empty=lib.querySelector("[data-library-empty]");
    const initialLimit=Number(lib.dataset.libraryLimit)||24;
    function indexedText(el) {
      // A search for the solution must not turn a clue into a giveaway.
      const visibleClue = el.matches('[data-riddle-card]') ? el.querySelector('summary') : el;
      return fold((visibleClue?.textContent||"")+" "+(el.dataset.libraryAliases||""));
    }
    const suggestions=lib.querySelector("[data-library-suggestions]");
    const groups=[...lib.querySelectorAll("[data-resource-group]")].map(node => ({
      node, label:node.dataset.resourceGroup, more:node.querySelector("[data-library-more]"),
      cards:[...node.querySelectorAll("[data-resource-card]")].map(el=>({el,text:indexedText(el),lyrics:el.dataset.libraryLyrics==="true",key:el.dataset.filterKey,title:el.dataset.libraryTitle,titleWords:fold((el.dataset.libraryTitle||"")+" "+(el.dataset.libraryAliases||"")).split(" "),number:el.dataset.libraryNumber})),
      limit:initialLimit
    }));
    let spotlight="";
    const lyricsUrl=lib.dataset.libraryLyricsIndex;
    let lyricsState=lyricsUrl?"idle":"unavailable";
    function loadLyricsIndex() {
      if(lyricsState!=="idle")return;
      lyricsState="loading";
      // The fixed, public file has no visitor query parameters or personal data.
      fetch(lyricsUrl,{cache:"force-cache",credentials:"same-origin"})
        .then(r=>{if(!r.ok)throw Error("Lyrics index unavailable");return r.json();})
        .then(data=>{
          if(!Array.isArray(data.hymns))throw Error("Invalid lyrics index");
          const lyrics=new Map(data.hymns.filter(row=>row.rights==="public-domain-text"&&typeof row.lyrics==="string")
            .map(row=>[row.id,fold(row.lyrics)]));
          for(const group of groups)for(const card of group.cards)card.lyricText=lyrics.get(card.el.id)||"";
          lyricsState="ready";filterCards(false);
        })
        .catch(()=>{lyricsState="unavailable";filterCards(false);});
    }

    function filterCards(reset) {
      if(reset){groups.forEach(g=>g.limit=initialLimit);spotlight="";}
      const q=fold(term.value).split(" ").filter(Boolean);let total=0;
      if(q.length)loadLyricsIndex();
      const hymnNumber=q.length===1&&/^\d+$/.test(q[0])?String(Number(q[0])):null;
      for(const g of groups){
        let n=0;
        for(const c of g.cards){
          const show=(!topic.value||topic.value===g.label)&&(!filter||!filter.value||filter.value===c.key)&&(!lyricsOnly||!lyricsOnly.checked||c.lyrics)&&(c.number&&hymnNumber?c.number===hymnNumber:q.every(w=>c.text.includes(w)||(c.lyricText||"").includes(w)));
          if(show)n++;
          c.el.hidden=!show||(n>g.limit&&c.el.id!==spotlight);
        }
        total+=n;
        g.node.hidden=n===0;
        g.more.hidden=n<=g.limit;
        if(!g.more.hidden)g.more.textContent=`Show ${Math.min(24,n-g.limit)} more`;
      }
      const unit=total===1?(lib.dataset.resourceLibrary==="stories"?"story":lib.dataset.resourceLibrary.replace(/s$/,"")):lib.dataset.resourceLibrary;
      const loading=!!q.length&&lyricsState==="loading";
      status.textContent=loading?`${total} ${unit} · checking full lyrics…`:`${total} ${unit}`;
      empty.hidden=total>0||loading;
      if(suggestions) {
        const qWords=q.filter(w=>w.length>3);
        const options=suggestions.querySelector("ul");
        options.replaceChildren();
        if(!loading&&!total&&qWords.length&&q.length<=8) {
          const possible=groups.flatMap(g=>(!topic.value||topic.value===g.label)?g.cards:[])
            .filter(c=>c.title&&(!filter||!filter.value||c.key===filter.value)&&(!lyricsOnly||!lyricsOnly.checked||c.lyrics)
              &&qWords.every(w=>c.titleWords.some(t=>near(w,t))));
          for(const c of possible.slice(0,4)) {
            const row=document.createElement("li"), link=document.createElement("a");
            link.href="#"+encodeURIComponent(c.el.id);
            link.textContent=c.title;
            row.append(link); options.append(row);
          }
        }
        suggestions.hidden=!options.children.length;
      }
    }
    function revealHash() {
      if(!location.hash)return;
      let id;
      try{id=decodeURIComponent(location.hash.slice(1));}catch(_){return;}
      for(const g of groups){
        const m=g.cards.find(c=>c.el.id===id);
        if(m){term.value="";topic.value="";if(filter)filter.value="";if(lyricsOnly)lyricsOnly.checked=false;spotlight=id;filterCards(false);m.el.scrollIntoView({block:"start"});return;}
        if(g.node.id===id){term.value="";topic.value="";if(filter)filter.value="";if(lyricsOnly)lyricsOnly.checked=false;filterCards(true);g.node.scrollIntoView({block:"start"});return;}
      }
    }
    term.addEventListener("input",()=>filterCards(true));
    topic.addEventListener("change",()=>filterCards(true));
    if(lyricsOnly)lyricsOnly.addEventListener("change",()=>filterCards(true));
    if(filter)filter.addEventListener("change",()=>filterCards(true));
    for(const g of groups)g.more.addEventListener("click",()=>{g.limit+=24;filterCards(false);});
    window.addEventListener("hashchange",revealHash);
    filterCards(true);revealHash();
  }
}());
