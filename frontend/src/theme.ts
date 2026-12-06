import type { ThemeConfig } from 'antd';

/**
 * Shared design tokens taken from the baseline document (011 US3). They are local
 * values only: no remote font, stylesheet or theme service is involved.
 */
export const theme: ThemeConfig = {
  token: {
    colorPrimary: '#315AE8',
    colorInfo: '#315AE8',
    colorBgLayout: '#F4F7FC',
    colorText: '#0F172A',
    borderRadius: 8,
    fontFamily: 'Vazirmatn, "Segoe UI", Tahoma, sans-serif',
  },
  components: {
    Layout: {
      headerBg: '#0F172A',
      siderBg: '#111C34',
      bodyBg: '#F4F7FC',
      headerHeight: 56,
    },
    Menu: {
      darkItemBg: '#111C34',
      darkItemSelectedBg: '#315AE8',
    },
  },
};

export default theme;
