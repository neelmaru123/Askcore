import { TypeOrmModuleOptions } from '@nestjs/typeorm';
import { DataSourceOptions } from 'typeorm';

interface PostgresEnv {
  DATABASE_URL?: string;
  DB_HOST?: string;
  DB_PORT?: string | number;
  DB_USERNAME?: string;
  DB_PASSWORD?: string;
  DB_DATABASE?: string;
  DB_SSL?: string;
}

/**
 * Build TypeORM PostgreSQL options from either DATABASE_URL or discrete DB_* env vars,
 * enabling TLS automatically for Neon or when DB_SSL=true / sslmode=require.
 */
export function buildPostgresOptions(
  env: PostgresEnv,
  overrides: Partial<TypeOrmModuleOptions> = {},
): DataSourceOptions {
  const url = env.DATABASE_URL?.trim();
  const host = env.DB_HOST || 'localhost';
  const useSsl =
    env.DB_SSL === 'true' ||
    (url ? url.includes('sslmode=require') || url.includes('.neon.tech') : false) ||
    host.includes('.neon.tech');

  const sslOption = useSsl ? { rejectUnauthorized: false } : false;

  if (url) {
    return {
      type: 'postgres',
      url,
      ssl: sslOption,
      synchronize: false,
      ...overrides,
    } as DataSourceOptions;
  }

  return {
    type: 'postgres',
    host,
    port: parseInt(String(env.DB_PORT || '5432'), 10),
    username: env.DB_USERNAME || 'postgres',
    password: env.DB_PASSWORD || 'password',
    database: env.DB_DATABASE || 'postgres',
    ssl: sslOption,
    synchronize: false,
    ...overrides,
  } as DataSourceOptions;
}
