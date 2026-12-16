import { Controller, Get, UseGuards } from '@nestjs/common';
import { AnalyticsService } from './analytics.service';
import { AdminRoleGuard } from '../../common/guards/admin-role.guard';

@Controller('/analytics')
export class AnalyticsController {
  constructor(private readonly analyticsService: AnalyticsService) {}

  @UseGuards(AdminRoleGuard)
  @Get('/dashboard')
  async getDashboardStats() {
    return this.analyticsService.getDashboardStats();
  }
}
