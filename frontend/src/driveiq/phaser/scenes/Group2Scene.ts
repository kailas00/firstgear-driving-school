import { svg } from "../street";
import { frames, woman } from "../actors";
import { front, junction, signal } from "../traffic";
import { glow, rear } from "../fleet";
import { smooth } from "../timeline";
import MainScene, { type Frame } from "./MainScene";

export default class Group2Scene extends MainScene {
  protected artwork() {
    const assets = super.artwork();
    if (this.scenario.id === 8) {
      for (let i = 0; i < frames; i++) assets["walk" + i] = woman(i);
    }
    return { ...assets, junction, signal, rear, taxi: this.scenario.id===10 ? svg(160,140,`
      <ellipse cx="80" cy="123" rx="75" ry="12" opacity=".27"/>
      <rect x="13" y="19" width="134" height="107" rx="25" fill="#e18c21" stroke="#73442d" stroke-width="3"/>
      <path d="M23 75l12-43h90l12 43z" fill="#3b6578"/>
      <path d="M24 90h18m76 0h18" stroke="#ad2222" stroke-width="12"/>
      <path d="M65 106h30" stroke="#fff0b4" stroke-width="10"/>
    `) : front("#ffbc41"), blue: front("#47a9b8"),
      amberGlow: glow("#ffaf00") };
  }

  private pole(x: number, y: number, scale: number) {
    this.add.image(x, y, "signal").setOrigin(.5, 1).setScale(scale);
    const lights = [0xff4233, 0xffb719, 0x35ef98].map((color, i) =>
      this.add.circle(x, y - (225 - i * 54) * scale, 20 * scale, color));
    return (active: number) => lights.forEach((light, i) => light.setVisible(i === active));
  }

  protected build() {
    const { id } = this.scenario;
    this.add.image(0, 0, "sky").setOrigin(0);
    this.add.image(0, 0, "junction").setOrigin(0);
    const main = this.pole(648, 286, .94);
    const other = this.pole(923, 243, .59);
    const glow = this.add.image(648, 125, "amberGlow");
    const taxi = this.add.image(0, 0, "taxi").setOrigin(.5, 1);
    const blue = this.add.image(0, 0, "blue").setOrigin(.5, 1);
    const queue = this.vehicle();
    queue.car.setScale(.55).setAngle(-8).setVisible(id === 9);
    const learner = this.vehicle();
    learner.car.setAngle(-8);
    learner.car.addAt(this.add.image(-27, -3, "rear").setOrigin(0), 1);
    const walker = id === 8 ? this.add.image(0,0,"walk0").setOrigin(.5,1).setScale(.8) : null;
    const warn = this.warning();
    return (p: Frame) => {
      const { approach: a, safe: s, risk: r } = p;
      const stopped = smooth(a / .81);
      let nose = 18 + 494 * a + 95 * smooth(s / .5) + 265 * r;
      let light = a < .62 ? 2 : s > .51 || r > .48 ? 0 : 1;
      let cross = 680 * smooth((s - .58) / .42) + 151 * r;
      let lane = 0;
      let brake = s > 0 || r > .8;
      let alertX = 806;
      if (id === 7) {
        light = a < .94 ? 2 : s > .69 ? 0 : 1;
        nose = 15 + 740 * a + 810 * s - (p.choice === 2 ? 72 : 0) * r;
        cross = 0;
        brake = r > 0;
        alertX = 660;
      } else if (id === 8) {
        light = s > .62 ? 2 : 0;
        const walk = .52 * smooth((a - .38) / .62) + .48 * smooth(s / .58);
        walker?.setPosition(701 + 23 * walk, 283 + 282 * walk)
          .setTexture("walk" + Math.floor(walk * 4.5 * frames) % frames);
        nose = 58 + stopped * 526 + 350 * smooth((s - .67) / .33) + 88 * r;
        lane = 470 * smooth((s - .77) / .23);
        brake = a > .65 && s < .68;
        cross = 0;
        alertX = 693;
      } else if (id === 9) {
        light = a < .75 ? 0 : 2;
        const depart = smooth((s - .22) / .78);
        queue.move(459 + 1120 * depart, 343 - 157 * depart, 2000 * depart, s < .23);
        nose = 24 + 322 * stopped + 935 * smooth((s - .43) / .57) + 86 * r;
        brake = a > .65 && s < .45;
        cross = 0;
        alertX = 440;
      } else if (id === 10) {
        light = this.reduced || Math.cos((a + s) * Math.PI * 12) > -.25 ? 1 : -1;
        nose = 22 + 493 * a + 62 * smooth(s / .45) + 978 * smooth((s - .5) / .5) + 145 * r;
        cross = 567 - 435 * a - 260 * smooth(s / .45);
        alertX = 683;
        brake = a > .87 && s < .45;
      }
      main(light);
      other(id === 10 ? -1 : cross > 0 ? 2 : 0);
      glow.setAlpha(light === 1 ? .46 : 0);
      const scale = .78 - .00016 * Math.min(nose, 890);
      const x = nose - 332 * scale;
      learner.car.setScale(scale).setAngle(-8 + (id === 8 ? 80 * smooth((s - .73) / .2) : 0));
      learner.move(x, 498 - .14 * x - 140 * scale + lane, nose / scale, brake);
      const place = (image: Phaser.GameObjects.Image, offset: number) => {
        image.setPosition(841 + .218 * offset, 232 + offset).setScale(.49 + .0016 * offset);
      };
      place(taxi, cross);
      if (id === 10) taxi.setPosition(751 - .12 * cross, 310 + cross);

      blue.setVisible(id !== 10);
      place(blue, -66 + (id === 10 ? 0 : .74 * cross));
      warn(alertX, 386, p);
    };
  }
}
