/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: false,
  productionBrowserSourceMaps: true,
  experimental: {
    serverActions: {
      bodySizeLimit: '1000mb', // или любой другой подходящий лимит
    },
  },
  images: {
    remotePatterns: [
      {
        protocol: 'https',
        hostname: 'bookface-images.s3.amazonaws.com',
      },
      {
        protocol: 'https',
        hostname: 'upload.wikimedia.org',
      },
      {
        protocol: 'https',
        hostname: 'ph-avatars.imgix.net',
      },
      {
        protocol: 'https',
        hostname: 'img.clerk.com',
      },
    ],
  },
};

export default nextConfig;
