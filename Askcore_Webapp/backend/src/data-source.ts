import { DataSource } from 'typeorm';
import * as dotenv from 'dotenv';
import { join } from 'path';
import { buildPostgresOptions } from './database/postgres-config';

dotenv.config();

export const AppDataSource = new DataSource(
  buildPostgresOptions(process.env, {
    logging: true,
    entities: [join(__dirname, '**', '*.entity.{ts,js}')],
    migrations: [join(__dirname, 'database', 'migrations', '*{.ts,.js}')],
    subscribers: [],
  }),
);
