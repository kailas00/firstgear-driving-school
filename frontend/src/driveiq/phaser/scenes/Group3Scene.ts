import { smooth } from "../timeline";
import type { Frame } from "./MainScene";
import RoadScene from "./RoadScene";

export default class Group3Scene extends RoadScene {
  protected plan({ approach:a, safe:s, risk:r }: Frame) {
    const id = this.scenario.id;
    const wait = [13,14,15].includes(id);
    const nose = 70 + 414*a + (wait ? 118*smooth(s/.28) + 985*smooth((s-.56)/.44)
      : 97*s + 959*smooth((s-.19)/.81)) + 191*r;
    return {
      nose, brake: r>.8 || (s>0 && s<(wait ? .55 : .28)),
      lead: id===15 ? 1280 - 283*a - 1120*smooth(s/.56) - 89*r : 648 + 150*a + 870*s,
      leadLane: id===15 ? 90 : 0,
    };
  }
}
