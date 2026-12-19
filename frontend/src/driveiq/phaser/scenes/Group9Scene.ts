import { smooth } from "../timeline";
import RoadScene from "./RoadScene";
import type { Frame } from "./MainScene";

export default class Group9Scene extends RoadScene {
  protected details() {
    const id = this.scenario.id;
    const info = this.add.text(29,32,"",{
      fontFamily:"Arial", fontSize:"30px", fontStyle:"bold",
      backgroundColor:"#17364b", color:"#fff8e6", padding:{x:15,y:10},
    });
    return ({approach:a,safe:s}:Frame) => {
      if (id===42) info.setText(Math.round(38-14*a-24*smooth(s/.24)+19*smooth((s-.58)/.42))+" km/h");
      if (id===43) info.setText(s>0 ? "Dipped headlights" : "Unlit road");
      if (id===44) info.setText(s>.59 ? "Gate open" : s>.26 ? "Gate opening" : "Gate closed to traffic");
    };
  }

  protected plan({approach:a, safe:s,risk:r}:Frame) {
    const rail = this.scenario.id===44;
    return {
      nose: 52 + 455*a + 112*smooth(s/.28) + 958*smooth((s-.64)/.36) + (rail ? 162 : 228)*r,
      brake: s>0 && s<.64 || r>.78,
    };
  }
}
