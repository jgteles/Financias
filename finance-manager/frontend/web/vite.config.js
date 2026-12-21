import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig({
    plugins: [react()],
    // Pastas do Windows montadas no Docker não avisam sobre mudanças: sem polling, a página fica desatualizada.
    server: { host: '0.0.0.0', port: 5173, watch: { usePolling: true, interval: 1000 } },
});
