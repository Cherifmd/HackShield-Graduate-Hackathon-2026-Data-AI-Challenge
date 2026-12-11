import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests',timeout:120000,workers:1,use:{baseURL:process.env.BASE_URL||'http://localhost:3000',trace:'off'},reporter:'list'});
