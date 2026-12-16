import { Module } from '@nestjs/common';
import { APP_GUARD } from '@nestjs/core';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { AccessTokenGuard } from './common/guards/access-token.guard';
import { TypeOrmModule } from '@nestjs/typeorm';
import { buildPostgresOptions } from './database/postgres-config';
import { AppController } from './app.controller';
import { AppService } from './app.service';
import { UsersModule } from './modules/users/users.module';
import { RolesModule } from './modules/roles/roles.module';
import { AssistantsModule } from './modules/assistants/assistants.module';
import { AuthModule } from './modules/auth/auth.module';
import { MailModule } from './modules/mail/mail.module';
import { RedisModule } from '@nestjs-modules/ioredis';
import { ConversationsModule } from './modules/conversations/conversations.module';
import { AnalyticsModule } from './modules/analytics/analytics.module';

@Module({
  imports: [
    ConfigModule.forRoot({
      isGlobal: true,
    }),
    TypeOrmModule.forRootAsync({
      imports: [ConfigModule],
      useFactory: (configService: ConfigService) =>
        buildPostgresOptions(
          {
            DATABASE_URL: configService.get<string>('DATABASE_URL'),
            DB_HOST: configService.get<string>('DB_HOST'),
            DB_PORT: configService.get<number>('DB_PORT'),
            DB_USERNAME: configService.get<string>('DB_USERNAME'),
            DB_PASSWORD: configService.get<string>('DB_PASSWORD'),
            DB_DATABASE: configService.get<string>('DB_DATABASE'),
            DB_SSL: configService.get<string>('DB_SSL'),
          },
          { entities: [__dirname + '/**/*.entity{.ts,.js}'] },
        ),
      inject: [ConfigService],
    }),
    RedisModule.forRootAsync({
      imports: [ConfigModule],
      useFactory: (configService: ConfigService) => {
        const redisUrl = configService.get<string>('REDIS_URL')?.trim();
        const host = configService.get<string>('REDIS_HOST', 'localhost');
        const port = configService.get<string>('REDIS_PORT', '6379');
        const keyPrefix = configService.get<string>(
          'REDIS_KEY_PREFIX',
          'askcore:',
        );
        const url = redisUrl || `redis://${host}:${port}`;
        const hasExplicitConfig = Boolean(
          redisUrl || configService.get<string>('REDIS_HOST'),
        );

        return {
          type: 'single',
          url,
          options: {
            keyPrefix,
            lazyConnect: !hasExplicitConfig,
            ...(url.startsWith('rediss://') ? { tls: {} } : {}),
          },
        };
      },
      inject: [ConfigService],
    }),
    UsersModule,
    RolesModule,
    AssistantsModule,
    AuthModule,
    MailModule,
    ConversationsModule,
    AnalyticsModule,
  ],
  controllers: [AppController],
  providers: [
    AppService,
    {
      provide: APP_GUARD,
      useClass: AccessTokenGuard,
    },
  ],
})
// trigger hot reload
export class AppModule {}
