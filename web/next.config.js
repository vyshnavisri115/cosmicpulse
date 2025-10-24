/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  transpilePackages: ['plotly.js-basic-dist'],
  output: 'standalone',
}

module.exports = nextConfig

