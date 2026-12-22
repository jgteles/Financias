import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig(function (_a) {
    var mode = _a.mode;
    var env = loadEnv(mode, '.', '');
    return {
        plugins: [react()],
        server: {
            host: '0.0.0.0',
            port: 5173,
            // Pastas do Windows montadas no Docker não avisam sobre mudanças: sem polling, a página fica desatualizada.
            watch: { usePolling: true, interval: 1000 },
            // Endereços do Tailscale, para abrir o app fora de casa.
            allowedHosts: ['.ts.net'],
            // O site e a API saem pelo mesmo endereço, então o app funciona em qualquer aparelho da rede.
            proxy: { '/api': { target: env.API_PROXY_TARGET || 'http://localhost:8000', changeOrigin: true } },
        },
    };
});
