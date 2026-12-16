import {
  CanActivate,
  ExecutionContext,
  ForbiddenException,
  Injectable,
} from '@nestjs/common';
import { DataSource } from 'typeorm';

@Injectable()
export class AdminRoleGuard implements CanActivate {
  constructor(private readonly dataSource: DataSource) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = context.switchToHttp().getRequest<{
      user?: { id?: string; sub?: string };
    }>();
    const userId = request.user?.id || request.user?.sub;
    if (!userId) {
      throw new ForbiddenException('Admin privileges required');
    }

    const rows = (await this.dataSource.query(
      `SELECT r.role_code
       FROM users u
       LEFT JOIN roles r ON r.id = u.role_id
       WHERE u.id = $1
       LIMIT 1`,
      [userId],
    )) as Array<{ role_code?: string | null }>;

    const roleCode = rows[0]?.role_code?.toUpperCase();
    if (roleCode !== 'ADMIN') {
      throw new ForbiddenException('Admin privileges required');
    }

    return true;
  }
}
