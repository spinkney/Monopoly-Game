"use strict";

const STARTING_MONEY = 1500;
const SAVE_KEY = "monopoly-web-autosave-v1";
const PLAYER_COLORS = ["#e63946", "#277da1", "#f4a261", "#6a994e"];
const TOKEN_ICONS = ["Top Hat", "Race Car", "Scottie Dog", "Battleship"];
const GROUP_COLORS = {
  brown: "#8b5a2b", "light blue": "#79c9e8", pink: "#d96bb3", orange: "#f39c35",
  red: "#d33f49", yellow: "#f2d64b", green: "#3f9b67", "dark blue": "#3556a8",
};

const property = (name, price, group, houseCost, rents) =>
  ({ name, kind: "property", price, group, houseCost, rents });

const SPACES = [
  { name: "GO · Collect $200", kind: "go" },
  property("Mediterranean Avenue", 60, "brown", 50, [2, 10, 30, 90, 160, 250]),
  { name: "Community Chest", kind: "chest" },
  property("Baltic Avenue", 60, "brown", 50, [4, 20, 60, 180, 320, 450]),
  { name: "Income Tax · Pay $200", kind: "tax", amount: 200 },
  { name: "Reading Railroad", kind: "station", price: 200 },
  property("Oriental Avenue", 100, "light blue", 50, [6, 30, 90, 270, 400, 550]),
  { name: "Chance", kind: "chance" },
  property("Vermont Avenue", 100, "light blue", 50, [6, 30, 90, 270, 400, 550]),
  property("Connecticut Avenue", 120, "light blue", 50, [8, 40, 100, 300, 450, 600]),
  { name: "Jail / Just Visiting", kind: "jail" },
  property("St. Charles Place", 140, "pink", 100, [10, 50, 150, 450, 625, 750]),
  { name: "Electric Company", kind: "utility", price: 150 },
  property("States Avenue", 140, "pink", 100, [10, 50, 150, 450, 625, 750]),
  property("Virginia Avenue", 160, "pink", 100, [12, 60, 180, 500, 700, 900]),
  { name: "Pennsylvania Railroad", kind: "station", price: 200 },
  property("St. James Place", 180, "orange", 100, [14, 70, 200, 550, 750, 950]),
  { name: "Community Chest", kind: "chest" },
  property("Tennessee Avenue", 180, "orange", 100, [14, 70, 200, 550, 750, 950]),
  property("New York Avenue", 200, "orange", 100, [16, 80, 220, 600, 800, 1000]),
  { name: "Free Parking", kind: "parking" },
  property("Kentucky Avenue", 220, "red", 150, [18, 90, 250, 700, 875, 1050]),
  { name: "Chance", kind: "chance" },
  property("Indiana Avenue", 220, "red", 150, [18, 90, 250, 700, 875, 1050]),
  property("Illinois Avenue", 240, "red", 150, [20, 100, 300, 750, 925, 1100]),
  { name: "B. & O. Railroad", kind: "station", price: 200 },
  property("Atlantic Avenue", 260, "yellow", 150, [22, 110, 330, 800, 975, 1150]),
  property("Ventnor Avenue", 260, "yellow", 150, [22, 110, 330, 800, 975, 1150]),
  { name: "Water Works", kind: "utility", price: 150 },
  property("Marvin Gardens", 280, "yellow", 150, [24, 120, 360, 850, 1025, 1200]),
  { name: "Go To Jail", kind: "go_to_jail" },
  property("Pacific Avenue", 300, "green", 200, [26, 130, 390, 900, 1100, 1275]),
  property("North Carolina Avenue", 300, "green", 200, [26, 130, 390, 900, 1100, 1275]),
  { name: "Community Chest", kind: "chest" },
  property("Pennsylvania Avenue", 320, "green", 200, [28, 150, 450, 1000, 1200, 1400]),
  { name: "Short Line", kind: "station", price: 200 },
  { name: "Chance", kind: "chance" },
  property("Park Place", 350, "dark blue", 200, [35, 175, 500, 1100, 1300, 1500]),
  { name: "Luxury Tax · Pay $100", kind: "tax", amount: 100 },
  property("Boardwalk", 400, "dark blue", 200, [50, 200, 600, 1400, 1700, 2000]),
];

const CHANCE = [
  ["Advance to GO and collect $200.", "move", 0], ["Bank pays you a dividend of $50.", "money", 50],
  ["Pay a speeding fine of $15.", "money", -15], ["Go directly to Jail.", "jail", 0],
  ["Go back three spaces.", "back", 3], ["Your building loan matures. Collect $150.", "money", 150],
  ["Get Out of Jail Free. Keep this card until needed.", "jail_card", 0],
];
const CHEST = [
  ["Bank error in your favor. Collect $200.", "money", 200], ["Doctor's fee. Pay $50.", "money", -50],
  ["From sale of stock you get $50.", "money", 50], ["Go directly to Jail.", "jail", 0],
  ["Holiday fund matures. Collect $100.", "money", 100], ["School fees. Pay $50.", "money", -50],
  ["Get Out of Jail Free. Keep this card until needed.", "jail_card", 0],
];

const $ = (selector) => document.querySelector(selector);
const escapeHtml = (value) => String(value).replace(/[&<>'"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" })[c]);
const money = (value) => `$${Number(value).toLocaleString()}`;
const DIE_SIDES = 6;
const RANDOM_BYTE_VALUES = 256;
// Accept the largest range divisible by six so every face has exactly 42 byte values.
const ACCEPTED_DIE_VALUES = RANDOM_BYTE_VALUES - (RANDOM_BYTE_VALUES % DIE_SIDES);
const browserRandomValues = (values) => {
  if (!globalThis.crypto?.getRandomValues) throw new Error("Secure random number generation is unavailable in this browser.");
  return globalThis.crypto.getRandomValues(values);
};
function randomDie(getRandomValues = browserRandomValues) {
  const sample = new Uint8Array(1);
  do {
    getRandomValues(sample);
  } while (sample[0] >= ACCEPTED_DIE_VALUES);
  return (sample[0] % DIE_SIDES) + 1;
}
const delay = (milliseconds) => new Promise(resolve => setTimeout(resolve, milliseconds));
const isPurchasable = (space) => ["property", "station", "utility"].includes(space.kind);

function tokenSvg(icon, color) {
  const stroke = "#18201c";
  if (icon === "Top Hat") return `<svg viewBox="0 0 32 32" aria-label="Top Hat"><rect x="8" y="5" width="16" height="17" rx="1" fill="${color}" stroke="${stroke}" stroke-width="2"/><rect x="3" y="21" width="26" height="6" rx="2" fill="${color}" stroke="${stroke}" stroke-width="2"/><path d="M10 8h12" stroke="white" stroke-width="1.5"/></svg>`;
  if (icon === "Race Car") return `<svg viewBox="0 0 32 32" aria-label="Race Car"><path d="M3 21l2-9 7-2 4-6h8l4 7 2 10z" fill="${color}" stroke="${stroke}" stroke-width="2"/><circle cx="9" cy="23" r="4" fill="${stroke}" stroke="white"/><circle cx="24" cy="23" r="4" fill="${stroke}" stroke="white"/><path d="M17 7h6" stroke="white" stroke-width="1.5"/></svg>`;
  if (icon === "Scottie Dog") return `<svg viewBox="0 0 32 32" aria-label="Scottie Dog"><path d="M5 17l-3-6M9 21v8m11-8v8" stroke="${stroke}" stroke-width="3"/><ellipse cx="14" cy="18" rx="10" ry="7" fill="${color}" stroke="${stroke}" stroke-width="2"/><circle cx="24" cy="10" r="7" fill="${color}" stroke="${stroke}" stroke-width="2"/><path d="M19 7l1-7 6 5" fill="${color}" stroke="${stroke}" stroke-width="2"/><circle cx="27" cy="9" r="1.2" fill="white"/></svg>`;
  return `<svg viewBox="0 0 32 32" aria-label="Battleship"><path d="M2 20h28l-6 8H8z" fill="${color}" stroke="${stroke}" stroke-width="2"/><rect x="11" y="12" width="12" height="8" fill="${color}" stroke="${stroke}" stroke-width="2"/><path d="M16 12V3m0 3l10 4" stroke="${stroke}" stroke-width="2"/><circle cx="15" cy="16" r="1.5" fill="white"/><circle cx="20" cy="16" r="1.5" fill="white"/></svg>`;
}

function rectForSpace(position) {
  if (position === 0) return [630, 630, 90, 90, "corner"];
  if (position <= 9) return [630 - position * 60, 630, 60, 90, "side-bottom"];
  if (position === 10) return [0, 630, 90, 90, "corner"];
  if (position <= 19) return [0, 630 - (position - 10) * 60, 90, 60, "side-left"];
  if (position === 20) return [0, 0, 90, 90, "corner"];
  if (position <= 29) return [90 + (position - 21) * 60, 0, 60, 90, "side-top"];
  if (position === 30) return [630, 0, 90, 90, "corner"];
  return [630, 90 + (position - 31) * 60, 90, 60, "side-right"];
}

function pipPositions(value) {
  const p = { tl: [25, 25], tc: [50, 25], tr: [75, 25], ml: [25, 50], mc: [50, 50], mr: [75, 50], bl: [25, 75], bc: [50, 75], br: [75, 75] };
  const layouts = { 1: ["mc"], 2: ["tl", "br"], 3: ["tl", "mc", "br"], 4: ["tl", "tr", "bl", "br"], 5: ["tl", "tr", "mc", "bl", "br"], 6: ["tl", "ml", "bl", "tr", "mr", "br"] };
  return layouts[value].map(key => p[key]);
}

const game = {
  players: [], owners: {}, propertyState: {}, current: 0, phase: "setup", lastRoll: 0, lastDice: [1, 1],
  doublesCount: 0, extraRollPending: false, pendingProperty: null, logs: [], animating: false, auction: null,

  freshPropertyState() {
    return Object.fromEntries(SPACES.map((space, position) => isPurchasable(space) ? [position, { mortgaged: false, buildings: 0 }] : null).filter(Boolean));
  },

  start(players) {
    this.players = players.map(player => ({ ...player, money: STARTING_MONEY, position: 0, jailed: false, jailTurns: 0, jailCards: 0, active: true }));
    this.owners = {}; this.propertyState = this.freshPropertyState(); this.current = 0; this.phase = "roll";
    this.lastRoll = 0; this.lastDice = [1, 1]; this.doublesCount = 0; this.extraRollPending = false;
    this.pendingProperty = null; this.logs = []; this.animating = false;
    this.log(`${this.players[0].name} starts the game.`);
    showGame(); this.render();
  },

  save() {
    if (this.phase === "setup" || this.phase === "game_over" || !this.players.length) return;
    const snapshot = {
      version: 1, savedAt: new Date().toISOString(), players: this.players, owners: this.owners,
      propertyState: this.propertyState, current: this.current,
      phase: this.phase === "auction" ? "decision" : this.phase,
      lastRoll: this.lastRoll, lastDice: this.lastDice, doublesCount: this.doublesCount,
      extraRollPending: this.extraRollPending, pendingProperty: this.pendingProperty,
      debtReturnPhase: this.debtReturnPhase || "end", logs: this.logs,
    };
    localStorage.setItem(SAVE_KEY, JSON.stringify(snapshot));
    $("#autosave-status").textContent = `Saved ${new Date().toLocaleTimeString()}`;
    updateResumeButton();
  },

  load(snapshot) {
    this.players = snapshot.players; this.owners = snapshot.owners || {}; this.propertyState = snapshot.propertyState || this.freshPropertyState();
    this.current = snapshot.current || 0; this.phase = ["roll", "extra_roll", "decision", "end", "debt"].includes(snapshot.phase) ? snapshot.phase : "roll";
    this.lastRoll = snapshot.lastRoll || 0; this.lastDice = snapshot.lastDice || [1, 1]; this.doublesCount = snapshot.doublesCount || 0;
    this.extraRollPending = !!snapshot.extraRollPending; this.pendingProperty = snapshot.pendingProperty ?? null;
    this.debtReturnPhase = snapshot.debtReturnPhase || "end"; this.logs = snapshot.logs || []; this.animating = false;
    this.log("Browser autosave resumed."); showGame(); this.render();
  },

  log(message) { this.logs.push(message); this.logs = this.logs.slice(-80); },
  currentPlayer() { return this.players[this.current]; },
  groupPositions(group) { return SPACES.map((space, i) => space.group === group ? i : -1).filter(i => i >= 0); },
  ownsGroup(owner, group) { const positions = this.groupPositions(group); return positions.length > 0 && positions.every(position => Number(this.owners[position]) === owner); },
  groupHasBuildings(group) { return this.groupPositions(group).some(position => this.propertyState[position].buildings > 0); },
  phaseAfterAction() { return this.extraRollPending && !this.currentPlayer().jailed ? "extra_roll" : "end"; },
  completeAction() { this.phase = this.phaseAfterAction(); },
  changeMoney(player, amount) { if (this.players[player].active) this.players[player].money += amount; },

  render() {
    renderBoard(); renderPlayers(); renderControls(); renderLog(); drawDie($("#die-one"), this.lastDice[0]); drawDie($("#die-two"), this.lastDice[1]);
    if (!this.animating) $("#dice-total").textContent = this.lastRoll ? `Total: ${this.lastRoll}` : "Roll the dice";
    this.save();
  },

  async rollDice() {
    if (!["roll", "extra_roll"].includes(this.phase) || this.animating) return;
    this.animating = true; renderControls(); $("#dice-total").textContent = "Rolling…";
    const final = [randomDie(), randomDie()];
    for (let frame = 0; frame < 10; frame += 1) {
      drawDie($("#die-one"), ((frame * 3 + 1) % 6) + 1, true);
      drawDie($("#die-two"), ((frame * 5 + 3) % 6) + 1, true);
      await delay(65);
    }
    this.animating = false; this.finishRoll(...final);
  },

  finishRoll(one, two) {
    const player = this.currentPlayer(); this.lastDice = [one, two]; this.lastRoll = one + two;
    this.log(`${player.name} rolled ${one} + ${two} = ${this.lastRoll}.`);
    if (player.jailed) { this.handleJailRoll(one, two); this.render(); return; }
    if (one === two) {
      this.doublesCount += 1;
      if (this.doublesCount === 3) {
        this.log(`Three consecutive doubles! ${player.name} goes directly to Jail without moving.`);
        this.sendToJail(this.current); this.phase = "end"; this.render(); return;
      }
      this.extraRollPending = true; this.log(`Doubles! ${player.name} will roll again after resolving this space.`);
    } else this.extraRollPending = false;
    this.movePlayer(this.current, this.lastRoll); this.resolveLanding(); this.render();
  },

  handleJailRoll(one, two) {
    const player = this.currentPlayer(); this.extraRollPending = false;
    if (one === two) {
      player.jailed = false; player.jailTurns = 0; this.log(`${player.name} rolled doubles and leaves Jail.`);
      this.movePlayer(this.current, this.lastRoll); this.resolveLanding(); return;
    }
    player.jailTurns += 1;
    if (player.jailTurns >= 3) {
      player.jailed = false; player.jailTurns = 0;
      this.log(`This was ${player.name}'s third failed attempt; they leave Jail and move by the roll.`);
      this.movePlayer(this.current, this.lastRoll); this.resolveLanding();
    } else { this.log(`No doubles. ${player.name} remains in Jail.`); this.phase = "end"; }
  },

  payJail() {
    const player = this.currentPlayer(); if (this.phase !== "roll" || !player.jailed || player.money < 50) return;
    player.money -= 50; player.jailed = false; player.jailTurns = 0; this.log(`${player.name} pays $50 and leaves Jail.`); this.render();
  },
  useJailCard() {
    const player = this.currentPlayer(); if (this.phase !== "roll" || !player.jailed || player.jailCards < 1) return;
    player.jailCards -= 1; player.jailed = false; player.jailTurns = 0; this.log(`${player.name} uses a Get Out of Jail Free card.`); this.render();
  },
  sendToJail(index) {
    const player = this.players[index]; player.position = 10; player.jailed = true; player.jailTurns = 0;
    this.doublesCount = 0; this.extraRollPending = false; this.log(`${player.name} goes to Jail.`);
  },
  movePlayer(index, steps) {
    const player = this.players[index]; const destination = player.position + steps;
    if (destination >= 40) { player.money += 200; this.log(`${player.name} passed GO and collected $200.`); }
    player.position = destination % 40;
  },
  moveTo(index, destination) {
    const player = this.players[index];
    if (destination < player.position) { player.money += 200; this.log(`${player.name} passed GO and collected $200.`); }
    player.position = destination;
  },

  resolveLanding() {
    const player = this.currentPlayer(); const position = player.position; const space = SPACES[position];
    this.log(`${player.name} landed on ${space.name}.`);
    if (isPurchasable(space)) {
      const owner = this.owners[position];
      if (owner === undefined) { this.pendingProperty = position; this.phase = "decision"; this.log(`It is unowned and costs ${money(space.price)}.`); return; }
      if (Number(owner) === this.current) this.log(`${player.name} already owns it.`);
      else if (this.propertyState[position].mortgaged) this.log(`${space.name} is mortgaged, so no rent is due.`);
      else {
        const rent = this.calculateRent(position, Number(owner)); this.log(`${player.name} pays ${money(rent)} rent to ${this.players[owner].name}.`);
        this.changeMoney(this.current, -rent); this.changeMoney(Number(owner), rent);
        if (player.money < 0) { this.enterDebt(this.phaseAfterAction()); return; }
      }
      this.completeAction(); return;
    }
    if (space.kind === "tax") {
      this.log(`${player.name} pays ${money(space.amount)} tax.`); this.changeMoney(this.current, -space.amount);
      if (player.money < 0) { this.enterDebt(this.phaseAfterAction()); return; }
    } else if (space.kind === "go_to_jail") this.sendToJail(this.current);
    else if (space.kind === "chance") { this.drawCard(CHANCE, "Chance"); return; }
    else if (space.kind === "chest") { this.drawCard(CHEST, "Community Chest"); return; }
    else if (space.kind === "parking") this.log("Free Parking — take a breather.");
    this.completeAction();
  },

  calculateRent(position, owner) {
    const space = SPACES[position];
    if (space.kind === "station") {
      const count = Object.entries(this.owners).filter(([pos, who]) => Number(who) === owner && SPACES[pos].kind === "station").length;
      return 25 * (2 ** (count - 1));
    }
    if (space.kind === "utility") {
      const count = Object.entries(this.owners).filter(([pos, who]) => Number(who) === owner && SPACES[pos].kind === "utility").length;
      return this.lastRoll * (count === 2 ? 10 : 4);
    }
    const buildings = this.propertyState[position].buildings;
    if (buildings) return space.rents[buildings];
    return this.ownsGroup(owner, space.group) ? space.rents[0] * 2 : space.rents[0];
  },

  buy() {
    if (this.phase !== "decision" || this.pendingProperty === null) return;
    const space = SPACES[this.pendingProperty], player = this.currentPlayer(); if (player.money < space.price) return;
    player.money -= space.price; this.owners[this.pendingProperty] = this.current;
    this.log(`${player.name} bought ${space.name} for ${money(space.price)}.`); this.pendingProperty = null; this.completeAction(); this.render();
  },
  decline() {
    if (this.phase !== "decision" || this.pendingProperty === null) return;
    this.log(`${this.currentPlayer().name} declined ${SPACES[this.pendingProperty].name}; it goes to auction.`);
    this.startAuction(this.pendingProperty);
  },

  startAuction(position) {
    this.phase = "auction";
    this.auction = { position, bid: 0, high: null, eligible: new Set(this.players.map((p, i) => p.active ? i : -1).filter(i => i >= 0)), cursor: this.current };
    $("#modal").oncancel = preventDialogClose; this.advanceAuction();
  },
  advanceAuction() {
    const a = this.auction; const challengers = [...a.eligible].filter(i => i !== a.high);
    if ((a.high !== null && challengers.length === 0) || (a.high === null && a.eligible.size === 0)) { this.finishAuction(); return; }
    let bidder = null;
    for (let offset = 1; offset <= this.players.length; offset += 1) {
      const candidate = (a.cursor + offset) % this.players.length;
      if (a.eligible.has(candidate) && candidate !== a.high) { bidder = candidate; break; }
    }
    if (bidder === null) { this.finishAuction(); return; }
    a.cursor = bidder; renderAuctionModal();
  },
  placeBid() {
    const amount = Number.parseInt($("#auction-amount").value, 10), a = this.auction;
    if (!Number.isInteger(amount) || amount <= a.bid) return alert(`Bid at least ${money(a.bid + 1)}.`);
    if (amount > this.players[a.cursor].money) return alert("You cannot bid more cash than you have.");
    a.bid = amount; a.high = a.cursor; this.log(`${this.players[a.cursor].name} bids ${money(amount)} for ${SPACES[a.position].name}.`); this.advanceAuction();
  },
  passAuction() { const a = this.auction; a.eligible.delete(a.cursor); this.log(`${this.players[a.cursor].name} passes in the auction.`); this.advanceAuction(); },
  finishAuction() {
    const a = this.auction;
    if (a.high === null) this.log(`No one bid on ${SPACES[a.position].name}; it remains with the bank.`);
    else { this.players[a.high].money -= a.bid; this.owners[a.position] = a.high; this.log(`${this.players[a.high].name} wins ${SPACES[a.position].name} for ${money(a.bid)}.`); }
    this.pendingProperty = null; this.auction = null; closeModal(); this.completeAction(); this.render();
  },

  drawCard(deck, name) {
    const [text, action, value] = deck[Math.floor(Math.random() * deck.length)]; this.log(`${name}: ${text}`);
    if (action === "money") { this.changeMoney(this.current, value); this.currentPlayer().money < 0 ? this.enterDebt(this.phaseAfterAction()) : this.completeAction(); }
    else if (action === "jail") { this.sendToJail(this.current); this.completeAction(); }
    else if (action === "jail_card") { this.currentPlayer().jailCards += 1; this.log(`${this.currentPlayer().name} keeps the Get Out of Jail Free card.`); this.completeAction(); }
    else if (action === "move") { this.moveTo(this.current, value); this.resolveLanding(); }
    else if (action === "back") { this.currentPlayer().position = (this.currentPlayer().position - value + 40) % 40; this.resolveLanding(); }
  },

  enterDebt(returnPhase) { this.phase = "debt"; this.debtReturnPhase = returnPhase; this.log(`${this.currentPlayer().name} owes ${money(-this.currentPlayer().money)}. Raise cash or declare bankruptcy.`); },
  checkDebt() { if (this.phase === "debt" && this.currentPlayer().money >= 0) { this.phase = this.debtReturnPhase; this.log(`${this.currentPlayer().name} raised enough cash to settle the debt.`); } },
  declareBankruptcy() {
    if (this.phase !== "debt" || !confirm(`Remove ${this.currentPlayer().name} from the game?`)) return;
    const player = this.currentPlayer(); player.active = false; player.jailed = false;
    Object.entries(this.owners).forEach(([position, owner]) => { if (Number(owner) === this.current) { delete this.owners[position]; this.propertyState[position] = { mortgaged: false, buildings: 0 }; } });
    this.log(`${player.name} is bankrupt. Their properties return to the bank.`);
    const active = this.players.map((p, i) => p.active ? i : -1).filter(i => i >= 0);
    if (active.length === 1) { this.phase = "game_over"; localStorage.removeItem(SAVE_KEY); this.render(); alert(`${this.players[active[0]].name} wins!`); return; }
    this.phase = "end"; this.render();
  },
  endTurn() {
    if (this.phase !== "end") return; this.doublesCount = 0; this.extraRollPending = false;
    for (let offset = 1; offset <= this.players.length; offset += 1) { const candidate = (this.current + offset) % this.players.length; if (this.players[candidate].active) { this.current = candidate; break; } }
    this.phase = "roll"; this.pendingProperty = null; this.log(`Pass the controls to ${this.currentPlayer().name}.`); this.render();
  },
};

function drawDie(element, value, rolling = false) {
  element.classList.toggle("rolling", rolling); element.innerHTML = "";
  pipPositions(value).forEach(([left, top]) => { const pip = document.createElement("span"); pip.className = "pip"; pip.style.left = `${left}%`; pip.style.top = `${top}%`; element.appendChild(pip); });
}

function renderBoard() {
  const board = $("#board"); board.querySelectorAll(".space,.board-token").forEach(node => node.remove());
  SPACES.forEach((space, position) => {
    const [x, y, width, height, side] = rectForSpace(position); const cell = document.createElement("div");
    cell.className = `space ${side} ${["chance", "chest"].includes(space.kind) ? "card" : ""}`;
    Object.assign(cell.style, { left: `${x / 7.2}%`, top: `${y / 7.2}%`, width: `${width / 7.2}%`, height: `${height / 7.2}%` });
    if (space.group) cell.innerHTML += `<span class="color-strip" style="--group-color:${GROUP_COLORS[space.group]}"></span>`;
    const owner = game.owners[position]; if (owner !== undefined) cell.innerHTML += `<span class="owner-dot" style="--owner:${game.players[owner].color}"></span>`;
    const state = game.propertyState[position];
    if (state?.mortgaged) cell.innerHTML += `<span class="building-mark mortgage-mark">M</span>`;
    else if (state?.buildings) cell.innerHTML += `<span class="building-mark">${state.buildings === 5 ? "HOTEL" : `${state.buildings}H`}</span>`;
    cell.innerHTML += `<span>${escapeHtml(space.name)}${space.price ? `<br>${money(space.price)}` : ""}</span>`; board.appendChild(cell);
  });
  const offsets = [[-13, -13], [13, -13], [-13, 13], [13, 13]];
  game.players.forEach((player, index) => {
    if (!player.active) return; const [x, y, width, height] = rectForSpace(player.position); const [dx, dy] = offsets[index];
    const token = document.createElement("div"); token.className = "board-token";
    token.style.left = `${((x + width / 2 + dx) / 720) * 100}%`; token.style.top = `${((y + height / 2 + dy) / 720) * 100}%`;
    token.innerHTML = tokenSvg(player.icon, player.color); board.appendChild(token);
  });
}

function renderPlayers() {
  $("#player-status").innerHTML = game.players.map((player, index) => {
    const holdings = Object.entries(game.owners).filter(([, owner]) => Number(owner) === index).map(([position]) => {
      const state = game.propertyState[position]; const suffix = state.mortgaged ? " (M)" : state.buildings === 5 ? " (hotel)" : state.buildings ? ` (${state.buildings}H)` : "";
      return `${SPACES[position].name}${suffix}`;
    });
    const jail = player.jailed ? ` · IN JAIL (${player.jailTurns}/3)` : ""; const cards = player.jailCards ? ` · ${player.jailCards} jail-free card(s)` : "";
    return `<article class="player-card ${index === game.current && game.phase !== "game_over" ? "current" : ""}" style="--player-color:${player.color}"><div class="player-heading"><span class="status-token">${tokenSvg(player.icon, player.color)}</span><span>${escapeHtml(player.name)}${player.active ? jail : " · BANKRUPT"}</span></div><div class="player-details">${money(player.money)} · ${holdings.length} properties${cards}${holdings.length ? `<br>${escapeHtml(holdings.join(", "))}` : ""}</div></article>`;
  }).join("");
}

function setEnabled(selector, enabled) { $(selector).disabled = !enabled; }
function renderControls() {
  const player = game.currentPlayer(); if (!player) return;
  const canRoll = ["roll", "extra_roll"].includes(game.phase) && !game.animating;
  $("#turn-label").textContent = game.phase === "game_over" ? "Game over" : `${player.name}'s turn${game.phase === "extra_roll" ? " — doubles!" : ""}`;
  $("#turn-label").style.color = player.color;
  $("#roll-button").textContent = player.jailed && game.phase === "roll" ? "Try to roll doubles" : game.phase === "extra_roll" ? "Roll again" : "Roll dice";
  setEnabled("#roll-button", canRoll); const jailChoice = player.jailed && game.phase === "roll" && !game.animating;
  setEnabled("#pay-jail", jailChoice && player.money >= 50); setEnabled("#use-card", jailChoice && player.jailCards > 0);
  const decision = game.phase === "decision" && game.pendingProperty !== null;
  setEnabled("#buy-button", decision && player.money >= SPACES[game.pendingProperty].price); setEnabled("#decline-button", decision);
  const canManage = ["roll", "extra_roll", "decision", "end", "debt"].includes(game.phase) && !game.animating;
  setEnabled("#manage-button", canManage && Object.values(game.owners).some(owner => Number(owner) === game.current));
  setEnabled("#trade-button", canManage && game.players.filter(p => p.active).length > 1);
  setEnabled("#bankrupt-button", game.phase === "debt"); setEnabled("#end-button", game.phase === "end");
}

function renderLog() { const log = $("#game-log"); log.textContent = game.logs.join("\n"); log.scrollTop = log.scrollHeight; }

function openModal(html) { $("#modal-content").innerHTML = html; if (!$("#modal").open) $("#modal").showModal(); }
function closeModal() { $("#modal").oncancel = null; if ($("#modal").open) $("#modal").close(); }
function preventDialogClose(event) { event.preventDefault(); }

function renderAuctionModal() {
  const a = game.auction, player = game.players[a.cursor];
  openModal(`<h2>Property auction</h2><h3>${escapeHtml(SPACES[a.position].name)}</h3><p>${a.high === null ? "No bids yet" : `High bid: ${money(a.bid)} by ${escapeHtml(game.players[a.high].name)}`}</p><p><strong>Pass the controls to <span style="color:${player.color}">${escapeHtml(player.name)}</span>.</strong><br>Available cash: ${money(player.money)}</p><label>Your bid <input id="auction-amount" type="number" min="${a.bid + 1}" max="${player.money}" value="${a.bid + 1}"></label><div class="modal-actions"><button id="auction-pass">Pass</button><button id="auction-bid" class="primary">Place bid</button></div>`);
  $("#auction-bid").onclick = () => game.placeBid(); $("#auction-pass").onclick = () => game.passAuction();
}

function openPropertyManager() {
  const owned = Object.entries(game.owners).filter(([, owner]) => Number(owner) === game.current).map(([position]) => Number(position)).sort((a, b) => a - b);
  const rows = owned.map(position => {
    const space = SPACES[position], state = game.propertyState[position];
    const status = state.mortgaged ? "Mortgaged" : space.kind === "property" ? state.buildings === 5 ? "Hotel" : state.buildings ? `${state.buildings} house(s)` : "Unimproved" : "Active";
    const group = space.group ? space.group : space.kind === "station" ? "Railroad" : "Utility";
    return `<tr><td>${escapeHtml(space.name)}</td><td>${escapeHtml(group)}</td><td>${status}</td><td>${space.kind === "property" ? `${money(space.houseCost)} each` : "—"}</td><td>${money(space.price / 2)}</td><td><div class="row-actions"><button data-manage="mortgage" data-position="${position}">Mortgage</button><button data-manage="unmortgage" data-position="${position}">Lift</button><button data-manage="build" data-position="${position}">Build</button><button data-manage="sell" data-position="${position}">Sell</button></div></td></tr>`;
  }).join("");
  openModal(`<h2>Manage ${escapeHtml(game.currentPlayer().name)}'s properties</h2><p>Cash: <strong>${money(game.currentPlayer().money)}</strong></p><table class="property-table"><thead><tr><th>Property</th><th>Group</th><th>Status</th><th>House / hotel</th><th>Mortgage</th><th>Actions</th></tr></thead><tbody>${rows}</tbody></table><div class="modal-actions"><button id="modal-done">Done</button></div>`);
  document.querySelectorAll("[data-manage]").forEach(button => button.onclick = () => manageProperty(Number(button.dataset.position), button.dataset.manage));
  $("#modal-done").onclick = () => { closeModal(); game.render(); };
}

function manageProperty(position, action) {
  const space = SPACES[position], state = game.propertyState[position], player = game.currentPlayer();
  if (action === "mortgage") {
    if (state.mortgaged) return alert("That property is already mortgaged.");
    if (space.kind === "property" && game.groupHasBuildings(space.group)) return alert("Sell every building in this color group first.");
    state.mortgaged = true; player.money += space.price / 2; game.log(`${player.name} mortgages ${space.name} for ${money(space.price / 2)}.`);
  } else if (action === "unmortgage") {
    if (!state.mortgaged) return alert("That property is not mortgaged."); const cost = Math.ceil((space.price / 2) * 1.1);
    if (player.money < cost) return alert(`Lifting this mortgage costs ${money(cost)}.`);
    player.money -= cost; state.mortgaged = false; game.log(`${player.name} lifts the mortgage on ${space.name} for ${money(cost)}.`);
  } else if (action === "build") {
    if (space.kind !== "property") return alert("You can only build on colored properties."); const positions = game.groupPositions(space.group);
    if (!game.ownsGroup(game.current, space.group)) return alert("Own the complete color group first.");
    if (positions.some(pos => game.propertyState[pos].mortgaged)) return alert("Lift every mortgage in this group first.");
    const levels = positions.map(pos => game.propertyState[pos].buildings);
    if (state.buildings >= 5) return alert("This property already has a hotel.");
    if (state.buildings !== Math.min(...levels)) return alert("Build evenly across the color group.");
    if (player.money < space.houseCost) return alert(`This building costs ${money(space.houseCost)}.`);
    player.money -= space.houseCost; state.buildings += 1; game.log(`${player.name} builds ${state.buildings === 5 ? "a hotel" : "a house"} on ${space.name}.`);
  } else if (action === "sell") {
    if (space.kind !== "property" || state.buildings === 0) return alert("There is no building to sell here."); const positions = game.groupPositions(space.group);
    if (state.buildings !== Math.max(...positions.map(pos => game.propertyState[pos].buildings))) return alert("Sell evenly across the color group.");
    const wasHotel = state.buildings === 5; state.buildings -= 1; player.money += space.houseCost / 2; game.log(`${player.name} sells a ${wasHotel ? "hotel" : "house"} on ${space.name}.`);
  }
  game.checkDebt(); game.render(); openPropertyManager();
}

function tradeable(position) { const space = SPACES[position]; return space.kind !== "property" || !game.groupHasBuildings(space.group); }
function openTrade(partnerIndex = null) {
  const partners = game.players.map((player, index) => player.active && index !== game.current ? index : -1).filter(i => i >= 0);
  const partner = partnerIndex ?? partners[0]; const left = Object.entries(game.owners).filter(([position, owner]) => Number(owner) === game.current && tradeable(Number(position))).map(([position]) => Number(position));
  const right = Object.entries(game.owners).filter(([position, owner]) => Number(owner) === partner && tradeable(Number(position))).map(([position]) => Number(position));
  const options = partners.map(index => `<option value="${index}" ${index === partner ? "selected" : ""}>${escapeHtml(game.players[index].name)}</option>`).join("");
  const checkboxes = (positions, side) => positions.length ? positions.map(pos => `<label><input type="checkbox" name="${side}-property" value="${pos}"> ${escapeHtml(SPACES[pos].name)}${game.propertyState[pos].mortgaged ? " — MORTGAGED" : ""}</label>`).join("") : "<p>No tradeable properties</p>";
  openModal(`<h2>Multi-property trade</h2><label>Trade with <select id="trade-partner">${options}</select></label><div class="modal-grid"><section><h3>${escapeHtml(game.currentPlayer().name)} offers</h3><div class="trade-list">${checkboxes(left, "left")}</div><label>Cash offered <input id="left-cash" type="number" min="0" value="0"></label></section><section><h3>${escapeHtml(game.players[partner].name)} offers</h3><div class="trade-list">${checkboxes(right, "right")}</div><label>Cash offered <input id="right-cash" type="number" min="0" value="0"></label></section></div><p>Holdings in an improved color group cannot be traded until all buildings in that group are sold.</p><div class="modal-actions"><button id="trade-cancel">Cancel</button><button id="trade-review" class="primary">Review with partner</button></div>`);
  $("#trade-partner").onchange = event => openTrade(Number(event.target.value)); $("#trade-cancel").onclick = closeModal;
  $("#trade-review").onclick = () => executeTrade(partner);
}

function executeTrade(partner) {
  const selected = name => [...document.querySelectorAll(`input[name="${name}"]:checked`)].map(input => Number(input.value));
  const leftProperties = selected("left-property"), rightProperties = selected("right-property");
  const leftCash = Number($("#left-cash").value), rightCash = Number($("#right-cash").value);
  if (![leftCash, rightCash].every(Number.isInteger) || leftCash < 0 || rightCash < 0) return alert("Enter nonnegative whole-dollar cash offers.");
  if (leftCash > game.currentPlayer().money || rightCash > game.players[partner].money) return alert("A player cannot offer more cash than they have.");
  if (!leftProperties.length && !leftCash) return alert(`${game.currentPlayer().name} must offer something.`);
  if (!rightProperties.length && !rightCash) return alert(`${game.players[partner].name} must offer something.`);
  const describe = (properties, cash) => [...properties.map(pos => SPACES[pos].name), ...(cash ? [money(cash)] : [])].join(", ");
  const summary = `${game.currentPlayer().name} gives: ${describe(leftProperties, leftCash)}\n\n${game.players[partner].name} gives: ${describe(rightProperties, rightCash)}\n\nPass the controls to ${game.players[partner].name}. Accept?`;
  if (!confirm(summary)) { game.log(`${game.players[partner].name} declined the trade.`); return; }
  game.currentPlayer().money += rightCash - leftCash; game.players[partner].money += leftCash - rightCash;
  leftProperties.forEach(pos => game.owners[pos] = partner); rightProperties.forEach(pos => game.owners[pos] = game.current);
  game.log(`Trade completed: ${game.currentPlayer().name} gave ${describe(leftProperties, leftCash)}; ${game.players[partner].name} gave ${describe(rightProperties, rightCash)}.`);
  game.checkDebt(); closeModal(); game.render();
}

function showRules() {
  openModal(`<h2>Local rules</h2><p>Each player starts with $1,500. Passing GO pays $200. Declined properties go to auction.</p><p>Own a complete color group to build. Houses and hotels must be built and sold evenly. Mortgage for half price and lift a mortgage for 110%.</p><p>Railroads pay $25/$50/$100/$200. Utilities pay 4× the roll when one is owned and 10× when both are owned. Mortgaged properties collect no rent.</p><p>Trades may combine cash and any number of properties. Improved groups must be sold down before trading.</p><p>Doubles grant another roll; three consecutive doubles send the player to Jail. In Jail, pay $50, use a retained card, or try doubles. The third failed attempt releases the player automatically.</p><div class="modal-actions"><button id="modal-done">Done</button></div>`);
  $("#modal-done").onclick = closeModal;
}

function renderSetupPlayers() {
  const count = Number($("#player-count").value); const container = $("#player-setup"); const previous = [...container.querySelectorAll(".setup-player")].map(row => ({ name: row.querySelector("[data-name]").value, icon: row.querySelector("[data-icon]").value, color: row.querySelector("[data-color]").value }));
  container.innerHTML = Array.from({ length: count }, (_, index) => {
    const profile = previous[index] || { name: `Player ${index + 1}`, icon: TOKEN_ICONS[index], color: PLAYER_COLORS[index] };
    return `<div class="setup-player"><span class="token-preview">${tokenSvg(profile.icon, profile.color)}</span><input data-name type="text" value="${escapeHtml(profile.name)}" aria-label="Player ${index + 1} name"><select data-icon aria-label="Player ${index + 1} piece">${TOKEN_ICONS.map(icon => `<option ${icon === profile.icon ? "selected" : ""}>${icon}</option>`).join("")}</select><input data-color type="color" value="${profile.color}" aria-label="Player ${index + 1} color"></div>`;
  }).join("");
  container.querySelectorAll("select,input[type=color]").forEach(control => control.oninput = refreshSetupPreviews);
}
function refreshSetupPreviews() { document.querySelectorAll(".setup-player").forEach(row => row.querySelector(".token-preview").innerHTML = tokenSvg(row.querySelector("[data-icon]").value, row.querySelector("[data-color]").value)); }
function setupPlayers() {
  const players = [...document.querySelectorAll(".setup-player")].map(row => ({ name: row.querySelector("[data-name]").value.trim(), icon: row.querySelector("[data-icon]").value, color: row.querySelector("[data-color]").value }));
  if (players.some(player => !player.name)) return alert("Every player needs a name.");
  if (new Set(players.map(player => player.name.toLowerCase())).size !== players.length) return alert("Every player needs a different name.");
  if (new Set(players.map(player => player.icon)).size !== players.length) return alert("Every player must choose a different piece.");
  game.start(players);
}

function savedSnapshot() { try { const value = JSON.parse(localStorage.getItem(SAVE_KEY)); return value?.version === 1 && value.players?.length >= 2 ? value : null; } catch { return null; } }
function updateResumeButton() { const snapshot = savedSnapshot(); $("#resume-game").classList.toggle("hidden", !snapshot); $("#save-summary").textContent = snapshot ? `Autosave: ${snapshot.players.filter(p => p.active).map(p => p.name).join(", ")}` : ""; }
function showGame() { $("#setup-screen").classList.add("hidden"); $("#game-screen").classList.remove("hidden"); }
function showSetup() { game.phase = "setup"; game.players = []; $("#game-screen").classList.add("hidden"); $("#setup-screen").classList.remove("hidden"); renderSetupPlayers(); updateResumeButton(); }

function initializeBrowser() {
  $("#player-count").onchange = renderSetupPlayers;
  $("#start-game").onclick = setupPlayers;
  $("#resume-game").onclick = () => { const snapshot = savedSnapshot(); if (snapshot) game.load(snapshot); };
  $("#roll-button").onclick = () => game.rollDice(); $("#pay-jail").onclick = () => game.payJail(); $("#use-card").onclick = () => game.useJailCard();
  $("#buy-button").onclick = () => game.buy(); $("#decline-button").onclick = () => game.decline(); $("#manage-button").onclick = openPropertyManager; $("#trade-button").onclick = () => openTrade();
  $("#bankrupt-button").onclick = () => game.declareBankruptcy(); $("#end-button").onclick = () => game.endTurn(); $("#rules-button").onclick = showRules;
  $("#new-game").onclick = () => { if (confirm("Delete this autosave and start a new game?")) { localStorage.removeItem(SAVE_KEY); closeModal(); showSetup(); } };
  document.addEventListener("keydown", event => { if (event.target.matches("input,select") || $("#modal").open) return; if (event.code === "Space") { event.preventDefault(); game.rollDice(); } if (event.code === "Enter") game.endTurn(); });
  renderSetupPlayers(); updateResumeButton();
}

if (typeof document !== "undefined") initializeBrowser();
if (typeof module !== "undefined") module.exports = { game, SPACES, CHANCE, CHEST, randomDie, rectForSpace, pipPositions, tokenSvg };
