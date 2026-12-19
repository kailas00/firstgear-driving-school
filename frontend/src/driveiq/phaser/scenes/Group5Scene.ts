import { smooth } from "../timeline";
import type { Frame } from "./MainScene";
import RoadScene from "./RoadScene";

export default class Group5Scene extends RoadScene {
  protected plan({ approach:a, safe:s, risk:r }: Frame) {
    const { id } = this.scenario;
    const base = 39 + 420*a;
    const stop = id===25 || id===27;
    return {
      nose: base + (stop ? 131*smooth(s/.29)+967*smooth((s-.62)/.38) : 1090*s) + (id===27 ? 180 : 234)*r,
      lane: id===23 ? 106*smooth(s/.44) : id===24 ? 21*r : 0,
      brake: (stop && s>0 && s<.61) || r>.8,
      lead: 490+272*a+128*smooth(s/.64),
      leadLane: -142*smooth((s+.1*a)/.75),
    };
  }
}
