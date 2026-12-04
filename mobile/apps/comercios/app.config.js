const { readFileSync } = require('node:fs');
const { resolve } = require('node:path');
const { parseEnv } = require('node:util');

module.exports = ({ config }) => {
  if (process.env.EXPO_NO_DOTENV !== '1') {
    try {
      const values = parseEnv(readFileSync(resolve(__dirname, '../../.env'), 'utf8'));
      for (const key of ['EXPO_PUBLIC_API_URL', 'EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY']) {
        if (!process.env[key] && values[key]) process.env[key] = values[key];
      }
    } catch (error) { if (error.code !== 'ENOENT') throw error; }
  }
  const androidGoogleMapsApiKey = process.env.EXPO_PUBLIC_GOOGLE_MAPS_ANDROID_API_KEY;
  return { ...config, plugins: [...(config.plugins || []), ...(androidGoogleMapsApiKey
    ? [['react-native-maps', { androidGoogleMapsApiKey }]] : [])] };
};
