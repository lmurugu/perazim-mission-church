/* Filter the static public library without sending queries anywhere. */
(function () {
  "use strict";
  const fold = s => s.normalize("NFKD").replace(/\p{M}/gu,"").toLocaleLowerCase("en").replace(/[^\p{L}\p{N}]+/gu," ").trim();
  for (const lib of document.querySelectorAll("[data-resource-library]")) {
    const controls=lib.querySelector("[data-library-controls]");
    if (!controls) continue;
    controls.hidden=false;
    const term=controls.querySelector("[data-library-search]"), topic=controls.querySelector("[data-library-topic]");
    const filter=controls.querySelector("[data-library-filter]");
    const status=lib.querySelector("[data-library-count]"), empty=lib.querySelector("[data-library-empty]");
    const initialLimit=Number(lib.dataset.libraryLimit)||24;
    const groups=[...lib.querySelectorAll("[data-resource-group]")].map(node => ({
      node, label:node.dataset.resourceGroup, more:node.querySelector("[data-library-more]"),
      cards:[...node.querySelectorAll("[data-resource-card]")].map(el=>({el,text:fold(el.textContent),key:el.dataset.filterKey,number:el.dataset.libraryNumber})),
      limit:initialLimit
    }));
    let spotlight="";
    function filterCards(reset) {
      if(reset){groups.forEach(g=>g.limit=initialLimit);spotlight="";}
      const q=fold(term.value).split(" ").filter(Boolean);let total=0;
      const hymnNumber=q.length===1&&/^\d+$/.test(q[0])?String(Number(q[0])):null;
      for(const g of groups){
        let n=0;
        for(const c of g.cards){
          const show=(!topic.value||topic.value===g.label)&&(!filter||!filter.value||filter.value===c.key)&&(c.number&&hymnNumber?c.number===hymnNumber:q.every(w=>c.text.includes(w)));
          if(show)n++;
          c.el.hidden=!show||(n>g.limit&&c.el.id!==spotlight);
        }
        total+=n;
        g.node.hidden=n===0;
        g.more.hidden=n<=g.limit;
        if(!g.more.hidden)g.more.textContent=`Show ${Math.min(24,n-g.limit)} more`;
      }
      const unit=total===1?lib.dataset.resourceLibrary.replace(/s$/,""):lib.dataset.resourceLibrary;
      status.textContent=`${total} ${unit}`;
      empty.hidden=total>0;
    }
    function revealHash() {
      if(!location.hash)return;
      let id;
      try{id=decodeURIComponent(location.hash.slice(1));}catch(_){return;}
      for(const g of groups){
        const m=g.cards.find(c=>c.el.id===id);
        if(m){term.value="";topic.value="";if(filter)filter.value="";spotlight=id;filterCards(false);m.el.scrollIntoView({block:"start"});return;}
        if(g.node.id===id){term.value="";topic.value="";if(filter)filter.value="";filterCards(true);g.node.scrollIntoView({block:"start"});return;}
      }
    }
    term.addEventListener("input",()=>filterCards(true));
    topic.addEventListener("change",()=>filterCards(true));
    if(filter)filter.addEventListener("change",()=>filterCards(true));
    for(const g of groups)g.more.addEventListener("click",()=>{g.limit+=24;filterCards(false);});
    window.addEventListener("hashchange",revealHash);
    filterCards(true);revealHash();
  }
}());
