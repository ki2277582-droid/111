import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.app111.story',
  appName: '111',
  webDir: 'www',
  // WebView 以 https://localhost 运行；允许明文流量（如本地调试 HTTP）
  server: {
    androidScheme: 'https',
    cleartext: true,
  },
  plugins: {
    // 让 fetch/XHR 走原生 HTTP，绕过 WebView 的 CORS 限制
    // —— 这样前端直连 DeepSeek API 在 APK 里也不会被跨域拦截
    CapacitorHttp: {
      enabled: true,
    },
    SplashScreen: {
      launchShowDuration: 0,
      backgroundColor: '#1a1a2e',
      showSpinner: false,
    },
  },
};

export default config;
