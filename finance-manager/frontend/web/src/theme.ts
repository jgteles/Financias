import { theme as antdTheme, type ThemeConfig } from 'antd'

/**
 * Cores do site. Os mesmos valores estão em :root no styles.css; mude os dois juntos.
 * As cinco cores da paleta são muito claras, por isso o fundo é escuro e o texto sobre
 * elas também. Amarelo: ação e seleção. Laranja: gastos. Verde-limão: entradas e lucro.
 */
export const palette = {
  yellow: '#ffde21',
  amber: '#ffc321',
  lemon: '#fff921',
  orange: '#ffa821',
  lime: '#b8ff21',
  danger: '#ff7b86',
  ink: '#f5f4e8',
  onColor: '#14140f',
  muted: '#b3b1a0',
  line: '#2e2e25',
  border: '#49493d',
  background: '#14140f',
  side: '#1a1a14',
  surface: '#1e1e18',
  raised: '#28281f',
}

const font = "'Hanken Grotesk', ui-sans-serif, system-ui, sans-serif"

export const chart = {
  grid: palette.line,
  axis: palette.border,
  cursor: palette.raised,
  label: palette.ink,
  tick: { fill: palette.muted, fontSize: 12 },
  tooltip: { borderRadius: 8, borderColor: palette.border, background: palette.raised, color: palette.ink, fontFamily: font },
}

// O tema escuro do Ant Design apaga as cores; aqui elas voltam aos tons exatos da paleta.
const exactColors = {
  colorPrimary: palette.yellow, colorPrimaryHover: palette.lemon, colorPrimaryActive: palette.amber,
  colorPrimaryBg: '#35321a', colorPrimaryBgHover: '#403c1e',
  colorLink: palette.yellow, colorLinkHover: palette.lemon, colorLinkActive: palette.amber,
  colorInfo: palette.yellow, colorSuccess: palette.lime, colorWarning: palette.amber, colorError: palette.danger,
}

export const theme: ThemeConfig = {
  algorithm: [antdTheme.darkAlgorithm, (_seed, map) => ({ ...(map ?? antdTheme.darkAlgorithm(_seed)), ...exactColors })],
  token: {
    colorPrimary: palette.yellow,
    colorPrimaryHover: palette.lemon,
    colorPrimaryActive: palette.amber,
    colorTextLightSolid: palette.onColor,
    colorLink: palette.yellow,
    colorLinkHover: palette.lemon,
    colorLinkActive: palette.amber,
    colorInfo: palette.yellow,
    colorInfoBg: palette.side,
    colorInfoBorder: palette.line,
    colorSuccess: palette.lime,
    colorSuccessBg: '#26301a',
    colorSuccessBorder: '#47602a',
    colorWarning: palette.amber,
    colorWarningBg: '#30280f',
    colorWarningBorder: '#5e4d1b',
    colorError: palette.danger,
    colorErrorBg: '#351d1f',
    colorErrorBorder: '#6b3439',
    colorText: palette.ink,
    colorTextHeading: palette.ink,
    colorTextSecondary: palette.muted,
    colorTextDescription: palette.muted,
    colorTextPlaceholder: '#99978a',
    colorBorder: palette.border,
    colorBorderSecondary: palette.line,
    colorBgBase: palette.background,
    colorBgLayout: palette.background,
    colorBgContainer: palette.surface,
    colorBgElevated: palette.raised,
    borderRadius: 8,
    borderRadiusLG: 12,
    fontFamily: font,
    fontSize: 15,
  },
  components: {
    Layout: { siderBg: palette.side, lightSiderBg: palette.side, headerBg: palette.background },
    Menu: {
      itemBg: 'transparent', itemColor: palette.muted, itemHoverColor: palette.ink, itemHoverBg: palette.raised,
      itemSelectedBg: '#35321a', itemSelectedColor: palette.yellow, itemHeight: 40, iconSize: 16,
    },
    Segmented: { trackBg: palette.raised, itemColor: palette.muted, itemHoverColor: palette.ink, itemSelectedBg: palette.yellow, itemSelectedColor: palette.onColor },
    Select: { optionSelectedBg: '#35321a', optionSelectedColor: palette.ink, optionActiveBg: '#33332a' },
    Table: { headerBg: 'transparent', headerColor: palette.muted, headerSplitColor: 'transparent', rowHoverBg: palette.raised },
    Button: {
      colorPrimary: palette.yellow, primaryColor: palette.onColor, dangerColor: palette.onColor, fontWeight: 500,
      primaryShadow: 'none', defaultShadow: 'none', dangerShadow: 'none',
    },
  },
}
