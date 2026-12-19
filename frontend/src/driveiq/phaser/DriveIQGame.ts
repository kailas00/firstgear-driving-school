import Phaser from "phaser";
import { scenarios } from "@/driveiq/data/scenarios";
import type { Bridge } from "./events";
import Group1Scene from "./scenes/Group1Scene";
import Group2Scene from "./scenes/Group2Scene";
import Group3Scene from "./scenes/Group3Scene";
import Group4Scene from "./scenes/Group4Scene";
import Group5Scene from "./scenes/Group5Scene";
import Group6Scene from "./scenes/Group6Scene";
import Group7Scene from "./scenes/Group7Scene";
import Group8Scene from "./scenes/Group8Scene";
import Group9Scene from "./scenes/Group9Scene";
import Group10Scene from "./scenes/Group10Scene";

const groups = [
  Group1Scene,
  Group2Scene,
  Group3Scene,
  Group4Scene,
  Group5Scene,
  Group6Scene,
  Group7Scene,
  Group8Scene,
  Group9Scene,
  Group10Scene,
];

export function createGame(parent: HTMLElement, bridge: Bridge, id: number) {
  const scenario = scenarios[id - 1];
  const Scene = groups[scenario.group - 1];
  return new Phaser.Game({
    type: Phaser.CANVAS,
    parent,
    width: 1280,
    height: 720,
    backgroundColor: "#dff5ff",
    scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
    audio: { noAudio: true },
    scene: new Scene(bridge, scenario),
  });
}
