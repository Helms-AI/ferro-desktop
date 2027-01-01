import './fonts';
import './tokens.css';
import './base.css';
import './site.css';
import { startBoard } from './board';
import { startCopy } from './copy';
import { startInstall } from './install';
import { startKeypad } from './keypad';
import { startMotion } from './motion';

startMotion();
startCopy();
startInstall();

const find = <T extends HTMLElement>(id: string, kind: new () => T): T => {
  const element = document.getElementById(id);
  if (!(element instanceof kind)) throw new Error(`The page has no #${id}`);
  return element;
};
startKeypad(find('keys', HTMLElement), find('sum', HTMLElement), find('total', HTMLElement), find('again', HTMLButtonElement));
startBoard(find('board', HTMLElement), find('board-says', HTMLElement));
