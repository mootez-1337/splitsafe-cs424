import { loadConfig } from './config.js';
import { createApp } from './app.js';

const config = loadConfig();
const { app, logger } = createApp(config);
app.listen(config.port, '127.0.0.1', () => {
  logger.info(`SplitSafe listening on ${config.baseUrl} (${config.env})`);
});
