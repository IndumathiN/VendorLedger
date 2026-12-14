
import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { HealthService } from './services/health.service';
import { RouterOutlet } from '@angular/router';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet],
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App implements OnInit {

  backendMessage = 'Checking backend...';

  constructor(
    private healthService: HealthService,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit(): void {

    this.healthService.checkBackend().subscribe({

      next: (response: string) => {
        console.log('Backend response:', response);

        this.backendMessage = response;

        this.cdr.detectChanges();
      },

      error: (error) => {
        console.error('Backend error:', error);
        this.backendMessage = 'Backend connection failed!';
        this.cdr.detectChanges();
      }
    });
  }
}
