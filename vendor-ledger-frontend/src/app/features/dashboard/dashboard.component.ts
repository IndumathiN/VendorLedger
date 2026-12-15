
import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';

import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';

import { DashboardService } from '../../core/services/dashboard.service';
import { DashboardSummary } from '../../models/dashboard-summary.model';
import { MatButtonModule } from '@angular/material/button';
@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [
    CommonModule,
    MatCardModule,
    MatIconModule,
    MatButtonModule
  ],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.scss'
})
export class DashboardComponent implements OnInit {

  summary: DashboardSummary | null = null;

  loading = true;
  errorMessage = '';

  constructor(
    private dashboardService: DashboardService,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit(): void {
    this.loadDashboard();
  }

  loadDashboard(): void {

    this.loading = true;
    this.errorMessage = '';

    this.dashboardService.getDashboardSummary().subscribe({

      next: (data) => {
        console.log('Dashboard summary:', data);

        this.summary = data;
        this.loading = false;

        this.cdr.markForCheck();
      },

      error: (error) => {
        console.error('Dashboard API error:', error);

        this.errorMessage =
          'Unable to load dashboard information. Please try again.';

        this.loading = false;

        this.cdr.markForCheck();
      }

    });
  }
}
