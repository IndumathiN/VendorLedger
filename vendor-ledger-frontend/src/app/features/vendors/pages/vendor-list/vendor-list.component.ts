
import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';

import { VendorService } from '../../../../core/services/vendor.service';
import { Vendor } from '../../../../models/vendor.model';

@Component({
  selector: 'app-vendor-list',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './vendor-list.component.html',
  styleUrl: './vendor-list.component.scss'
})
export class VendorListComponent implements OnInit {

  vendors: Vendor[] = [];
  loading = false;
  errorMessage = '';

  constructor(
    private vendorService: VendorService,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit(): void {
    this.loadVendors();
  }

  loadVendors(): void {
    this.loading = true;
    this.errorMessage = '';

    this.vendorService.getAllVendors().subscribe({

      next: (data) => {
        console.log('Vendors loaded:', data);

        this.vendors = data;
        this.loading = false;

        // Notify Angular that the view needs updating
        this.cdr.markForCheck();
      },

      error: (error) => {
        console.error('Error loading vendors:', error);

        this.errorMessage = 'Unable to load vendors. Please try again.';
        this.loading = false;

        this.cdr.markForCheck();
      }
    });
  }
}
