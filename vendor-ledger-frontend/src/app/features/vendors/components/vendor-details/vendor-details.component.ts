
import { Component, Inject, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { VendorService } from '../../../../core/services/vendor.service';
import { Vendor } from '../../../../models/vendor.model';

@Component({
  selector: 'app-vendor-details',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule
  ],
  templateUrl: './vendor-details.component.html',
  styleUrl: './vendor-details.component.scss'
})
export class VendorDetailsComponent implements OnInit {

  vendor: Vendor | null = null;
  loading = true;
  errorMessage = '';

  constructor(
    @Inject(MAT_DIALOG_DATA) public data: { vendorId: number },
    private dialogRef: MatDialogRef<VendorDetailsComponent>,
    private vendorService: VendorService,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit(): void {
    this.vendorService.getVendorById(this.data.vendorId).subscribe({
      next: (data) => {
        this.vendor = data;
        this.loading = false;
        this.cdr.markForCheck();
      },
      error: () => {
        this.errorMessage = 'Unable to load vendor details.';
        this.loading = false;
        this.cdr.markForCheck();
      }
    });
  }

  close(): void {
    this.dialogRef.close();
  }
}
