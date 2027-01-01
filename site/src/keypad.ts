import { reducedMotion } from './motion';

interface Key { readonly face: string; readonly name: string; readonly typed: readonly string[] }

const KEYS: readonly Key[] = [
  { face: '7', name: '7', typed: ['7'] }, { face: '8', name: '8', typed: ['8'] }, { face: '9', name: '9', typed: ['9'] }, { face: '×', name: 'Multiply', typed: ['*', 'x'] },
  { face: '4', name: '4', typed: ['4'] }, { face: '5', name: '5', typed: ['5'] }, { face: '6', name: '6', typed: ['6'] }, { face: '−', name: 'Subtract', typed: ['-'] },
  { face: '1', name: '1', typed: ['1'] }, { face: '2', name: '2', typed: ['2'] }, { face: '3', name: '3', typed: ['3'] }, { face: '+', name: 'Add', typed: ['+'] },
  { face: '±', name: 'Change sign', typed: [] }, { face: '0', name: '0', typed: ['0'] }, { face: '.', name: 'Point', typed: ['.'] }, { face: '=', name: 'Equals', typed: ['='] },
];

/** When each press landed in the recorded Calculator run, in milliseconds from the first. */
const RECORDED: readonly (readonly [face: string, at: number])[] = [['7', 0], ['×', 708], ['6', 1436], ['=', 2220]];

const show = (value: number): string => {
  const plain = String(Number(value.toPrecision(9)));
  return (plain.length > 11 ? value.toExponential(4) : plain).replace('-', '−');
};

/** The sum so far, worked out from left to right as Calculator's basic mode does for these keys. */
class Sum {
  #left = 0; #sign = ''; #entry = ''; #line = ''; #done = false;

  press(face: string): void {
    if (/[\d.]/.test(face)) {
      if (this.#done) { this.#line = ''; this.#sign = ''; this.#entry = ''; this.#done = false; }
      if (this.#entry.length < 9 && !(face === '.' && this.#entry.includes('.'))) this.#entry = this.#entry === '0' && face !== '.' ? face : this.#entry + face;
    } else if (face === '±') {
      this.#entry = String(-Number(this.#done ? this.#left : this.#entry));
      if (this.#done) { this.#line = ''; this.#sign = ''; this.#done = false; }
    } else if (face === '=') {
      if (!this.#sign || this.#done) return;
      this.#line = `${show(this.#left)}${this.#sign}${show(Number(this.#entry))}`;
      this.#work();
      this.#done = true;
    } else {
      if (!this.#done) this.#work();
      this.#sign = face; this.#entry = ''; this.#done = false; this.#line = `${show(this.#left)}${face}`;
    }
  }

  #work(): void {
    const right = Number(this.#entry);
    this.#left = this.#sign === '×' ? this.#left * right : this.#sign === '−' ? this.#left - right : this.#sign === '+' ? this.#left + right : right;
  }

  get line(): string { return this.#line; }
  get total(): string { return this.#done || (this.#sign && !this.#entry) ? show(this.#left) : this.#entry.endsWith('.') ? this.#entry : show(Number(this.#entry)); }
}

/** Puts working keys over the photographed ones and replays the recorded run. */
export function startKeypad(box: HTMLElement, line: HTMLElement, total: HTMLElement, again: HTMLButtonElement): void {
  let sum = new Sum();
  let timers: number[] = [];
  let replaying = false;
  const buttons = new Map<string, HTMLButtonElement>();

  const press = (face: string): void => {
    sum.press(face);
    line.textContent = sum.line || '\u00a0';
    total.textContent = sum.total;
    const key = buttons.get(face);
    if (!key) return;
    key.dataset['down'] = '';
    timers.push(window.setTimeout(() => { delete key.dataset['down']; }, 420));
  };
  const stop = (): void => {
    timers.forEach(clearTimeout);
    timers = [];
    buttons.forEach(key => { delete key.dataset['down']; });
  };
  /** The visitor's own press. It ends a replay and starts a new sum. */
  const use = (face: string): void => {
    stop();
    if (replaying) sum = new Sum();
    replaying = false;
    press(face);
  };
  const replay = (): void => {
    stop();
    replaying = true;
    sum = new Sum();
    line.textContent = '\u00a0';
    total.textContent = '0';
    for (const [face, at] of RECORDED) timers.push(window.setTimeout(() => { press(face); if (face === '=') replaying = false; }, 500 + at));
  };

  for (const { face, name } of KEYS) {
    const key = document.createElement('button');
    key.type = 'button';
    key.ariaLabel = name;
    key.innerHTML = `<span>${face}</span>`;
    // Safari leaves a clicked button without focus, and typing needs it.
    key.addEventListener('click', () => { use(face); key.focus({ preventScroll: true }); });
    buttons.set(face, key);
    box.append(key);
  }
  // Typing works only while the keypad has focus, so the page takes no keys from anyone else.
  box.addEventListener('keydown', event => {
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    const key = KEYS.find(key => key.typed.includes(event.key));
    if (!key) return;
    event.preventDefault();
    use(key.face);
    buttons.get(key.face)?.focus();
  });
  again.addEventListener('click', replay);
  if (!reducedMotion.matches) replay();
}
