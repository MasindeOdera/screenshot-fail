/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Allow <img>/<video> from the API (which serves /media/*).
  images: { unoptimized: true },
};

module.exports = nextConfig;
