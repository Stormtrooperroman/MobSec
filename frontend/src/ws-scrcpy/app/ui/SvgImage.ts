import KeyboardSVG from '../../public/images/skin-light/ic_keyboard_678_48dp.svg?raw';
import MoreSVG from '../../public/images/skin-light/ic_more_horiz_678_48dp.svg?raw';
import CameraSVG from '../../public/images/skin-light/ic_photo_camera_678_48dp.svg?raw';
import PowerSVG from '../../public/images/skin-light/ic_power_settings_new_678_48px.svg?raw';
import VolumeDownSVG from '../../public/images/skin-light/ic_volume_down_678_48px.svg?raw';
import VolumeUpSVG from '../../public/images/skin-light/ic_volume_up_678_48px.svg?raw';
import BackSVG from '../../public/images/skin-light/System_Back_678.svg?raw';
import HomeSVG from '../../public/images/skin-light/System_Home_678.svg?raw';
import OverviewSVG from '../../public/images/skin-light/System_Overview_678.svg?raw';
import CancelSVG from '../../public/images/buttons/cancel.svg?raw';
import OfflineSVG from '../../public/images/buttons/offline.svg?raw';
import RefreshSVG from '../../public/images/buttons/refresh.svg?raw';
import SettingsSVG from '../../public/images/buttons/settings.svg?raw';
import MenuSVG from '../../public/images/buttons/menu.svg?raw';
import ArrowBackSVG from '../../public/images/buttons/arrow_back.svg?raw';
import ToggleOnSVG from '../../public/images/buttons/toggle_on.svg?raw';
import ToggleOffSVG from '../../public/images/buttons/toggle_off.svg?raw';

export enum Icon {
  BACK,
  HOME,
  OVERVIEW,
  POWER,
  VOLUME_UP,
  VOLUME_DOWN,
  MORE,
  CAMERA,
  KEYBOARD,
  CANCEL,
  OFFLINE,
  REFRESH,
  SETTINGS,
  MENU,
  ARROW_BACK,
  TOGGLE_ON,
  TOGGLE_OFF,
}

export default class SvgImage {
  static Icon = Icon;
  private static getSvgString(type: Icon): string {
    switch (type) {
      case Icon.KEYBOARD:
        return KeyboardSVG;
      case Icon.MORE:
        return MoreSVG;
      case Icon.CAMERA:
        return CameraSVG;
      case Icon.POWER:
        return PowerSVG;
      case Icon.VOLUME_DOWN:
        return VolumeDownSVG;
      case Icon.VOLUME_UP:
        return VolumeUpSVG;
      case Icon.BACK:
        return BackSVG;
      case Icon.HOME:
        return HomeSVG;
      case Icon.OVERVIEW:
        return OverviewSVG;
      case Icon.CANCEL:
        return CancelSVG;
      case Icon.OFFLINE:
        return OfflineSVG;
      case Icon.REFRESH:
        return RefreshSVG;
      case Icon.SETTINGS:
        return SettingsSVG;
      case Icon.MENU:
        return MenuSVG;
      case Icon.ARROW_BACK:
        return ArrowBackSVG;
      case Icon.TOGGLE_ON:
        return ToggleOnSVG;
      case Icon.TOGGLE_OFF:
        return ToggleOffSVG;
      default:
        return '';
    }
  }
  public static create(type: Icon): Element {
    try {
      const svgString = this.getSvgString(type);
      if (!svgString) {
        console.warn(`No SVG found for icon type: ${type}`);
        return document.createElement('span');
      }

      const dummy = document.createElement('div');
      dummy.innerHTML = svgString;
      
      const svg = dummy.children[0];
      if (!svg) {
        console.warn(`Failed to create SVG element for icon type: ${type}`);
        return document.createElement('span');
      }

      const titles = svg.getElementsByTagName('title');
      if (titles && titles.length > 0) {
        for (let i = 0; i < titles.length; i++) {
          const title = titles[i];
          if (title && title.parentNode) {
            title.parentNode.removeChild(title);
          }
        }
      }

      return svg;
    } catch (error) {
      console.error(`Error creating SVG for icon type ${type}:`, error);
      return document.createElement('span');
    }
  }
}
