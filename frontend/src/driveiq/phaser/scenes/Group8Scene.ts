import { svg } from "../street";
import { smooth } from "../timeline";
import RoadScene from "./RoadScene";
import type { Frame } from "./MainScene";

export default class Group8Scene extends RoadScene {
  protected artwork() {
    return { ...super.artwork(), gap: svg(420, 44, `
      <path d="M6 22h408M25 7L6 22l19 15M395 7l19 15-19 15" stroke="#ffe58d" stroke-width="6" fill="none"/>`) };
  }

  protected details() {
    const id = this.scenario.id;
    const arrow = this.add.image(0,456,"gap").setOrigin(0,.5).setVisible(id!==41);
    const label = this.add.text(645,48,"",{
      fontFamily:"Arial", fontStyle:"bold", fontSize:"32px", color:"#fffce6",
      backgroundColor:"#203649", padding:{ x:18,y:10 },
    }).setOrigin(.5,0);
    return (p: Frame) => {
      const {nose,lead} = this.plan(p);
      arrow.setPosition(nose+9,440).setDisplaySize(Math.max(3,lead-nose-20),30);
      const speed = 42 - 30*smooth(p.safe/.29);
      const gap = (lead-nose)/(id===39 ? 196 : 135);
      label.setText(id===41 ? Math.round(speed)+" km/h" : "Time gap   "+gap.toFixed(1)+" s");
    };
  }

  protected plan({ approach:a, safe:s, risk:r }: Frame) {
    if (this.scenario.id === 41) {
      return { nose: 35+439*a+180*smooth(s/.33)+898*smooth((s-.3)/.7)+312*r, brake:s>0 && s<.3, lead:0 };
    }
    const travel = 325*a + 230*s;
    const rain = this.scenario.id === 40;
    return {
      nose: 133+travel-(rain?202:65)*smooth(s/.84)+221*r,
      lead: 406+travel+79*smooth(s/.87),
      brake: s>0 && s<.6,
    };
  }
}
