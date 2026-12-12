/* Two self-contained website samples. No network, analytics, or account state. */
(function () {
  "use strict";
  const lampStart = Object.freeze([0,1,2,3,5,8,6,4,7]);
  const wordBank = Object.freeze(["ceasing.", "Pray", "without"]);
  function adjacent(a,b) {
    return (Math.abs(Math.floor(a/3)-Math.floor(b/3)) + Math.abs(a%3-b%3)) === 1;
  }
  function lampMove(board,pos) {
    const hole = board.indexOf(8);
    if (!Number.isInteger(pos) || pos < 0 || pos >= 9 || !adjacent(pos,hole)) return board;
    const next = board.slice();
    [next[hole], next[pos]] = [next[pos], next[hole]];
    return next;
  }
  function lampSolved(board) { return board.length === 9 && board.every((v,i) => v === i); }
  function verseSolved(order) { return order.length === 3 && order[0] === 1 && order[1] === 2 && order[2] === 0; }
  function controllingKey(node, id, index) {
    node.dataset[id] = index;
  }
  function makeButton(text,label,action) {
    const node = document.createElement("button");
    node.type = "button";
    node.textContent = text;
    if (label) node.setAttribute("aria-label",label);
    node.addEventListener("click",action);
    return node;
  }
  function setupLamp(root) {
    const grid=root.querySelector("[data-board]"), status=root.querySelector("[data-game-status]");
    let board=lampStart.slice(), moves=0;
    function draw(focusTile) {
      const hole=board.indexOf(8), done=lampSolved(board), frag=document.createDocumentFragment();
      board.forEach((tile,i) => {
        if(tile===8 && !done) {
          const empty=document.createElement("span");
          empty.className="app-lamp-empty"; empty.setAttribute("aria-label","Empty space"); frag.append(empty);
          return;
        }
        if(done) {
          const square=document.createElement("span"); square.dataset.tile=tile; frag.append(square); return;
        }
        const button=makeButton("",`Tile ${tile+1}, row ${Math.floor(i/3)+1}, column ${i%3+1}`,() => {
          const next=lampMove(board,i);
          if(next!==board) { board=next; moves++; draw(tile); }
          else status.textContent="Only a tile beside the empty space can slide.";
        });
        controllingKey(button,"tile",tile);
        button.setAttribute("aria-disabled",String(!adjacent(i,hole)));
        frag.append(button);
      });
      grid.replaceChildren(frag);
      status.textContent=done?`Picture complete in ${moves} moves.`:moves?`${moves} ${moves===1?"move":"moves"} · Keep sliding.`:"Slide a tile next to the empty space.";
      if(focusTile!==undefined) {
        const tile=grid.querySelector(`button[data-tile="${focusTile}"]`);
        (tile||root.querySelector("[data-reset]")).focus();
      }
    }
    root.querySelector("[data-reset]").addEventListener("click",()=>{board=lampStart.slice();moves=0;draw();});
    draw();
  }
  function setupVerse(root) {
    const slots=root.querySelector("[data-slots]"), bank=root.querySelector("[data-tokens]"), status=root.querySelector("[data-game-status]");
    let order=[];
    function draw(focusWord) {
      slots.replaceChildren();bank.replaceChildren();
      if(!order.length) {const hint=document.createElement("span"); hint.textContent="Your verse goes here"; slots.append(hint);}
      order.forEach((i,pos)=>{
        const button=makeButton(wordBank[i],"Remove "+wordBank[i],()=>{order.splice(pos,1);draw(i);});
        controllingKey(button,"word",i);slots.append(button);
      });
      wordBank.forEach((word,i)=>{
        if(order.includes(i)) return;
        const button=makeButton(word,"Add "+word,()=>{order.push(i);draw(i);});
        controllingKey(button,"word",i);bank.append(button);
      });
      status.textContent=verseSolved(order)?"Verse complete. Pray without ceasing.":order.length===3?"Not quite. Tap a word above to move it.":order.length?"Keep building. Tap above to undo.":"Tap a word to start.";
      if(focusWord!==undefined) (root.querySelector(`button[data-word="${focusWord}"]`)||root.querySelector("[data-reset]")).focus();
    }
    root.querySelector("[data-reset]").addEventListener("click",()=>{order=[];draw();});
    draw();
  }
  if(typeof module!=="undefined" && module.exports) module.exports={lampStart,lampMove,lampSolved,verseSolved};
  if(typeof document!=="undefined") {
    document.querySelectorAll('[data-game-demo="lamp"]').forEach(setupLamp);
    document.querySelectorAll('[data-game-demo="verse"]').forEach(setupVerse);
  }
}());
