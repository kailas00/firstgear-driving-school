import { smooth } from "../timeline";
import type { Frame } from "./MainScene";
import RoadScene from "./RoadScene";

export default class Group4Scene extends RoadScene {
  protected details() {
    const { id } = this.scenario;
    const display = this.add.text(32, 27, "", {
      fontFamily: "Arial", fontSize: "34px", fontStyle: "bold",
      color: "#ffffff", backgroundColor: "#152e47", padding: { x: 18, y: 10 },
    });
    return ({ safe:s, risk:r }: Frame) => {
      let text = "";
      if (id===18) text = Math.round(65 - 16*smooth(s/.29) + 4*r) + " km/h";
      if (id===21 && s>.25 && s<.59) text = "0 km/h";
      if (id===17 && s>.2) text = "Alternative route";
      if (id===22 && r>.3) text = "Horn";
      display.setVisible(!!text).setText(text);
    };
  }

  protected plan({ approach:a, safe:s, risk:r }: Frame) {
    const { id } = this.scenario;
    const base = 37 + 431*a;
    const wait = 131*smooth(s/.26);
    const go = 970*smooth((s-.6)/.4);
    switch (id) {
      case 17:
        return { nose: base + wait + go + 300*r, brake: s>0 && s<.6,
          lane: -94*r };
      case 19:
        return { nose: base + 412*s + 294*r, lane: 118*smooth(r/.63),
          lead: 357+414*a+461*s, brake: r>.77 };
      case 20:
        return { nose: base + 700*smooth(s) + 456*r, lane: -79*smooth((s-.71)/.29)-57*r, brake:s>.8 || r>.7 };
      case 21:
        return { nose: base + wait + go + 236*r, brake:s>0 && s<.6,
          lead: 687 + 138*a + 765*smooth(s/.53) };
      default:
        return { nose: base + 1086*(.47*s+.53*smooth(s)) + 119*r, brake: id===18 && s>0 && s<.29 };
    }
  }
}
