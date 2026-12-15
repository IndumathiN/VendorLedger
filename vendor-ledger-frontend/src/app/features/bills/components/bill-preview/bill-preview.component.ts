import { Component, Inject, OnInit, OnDestroy, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';

import { BillService } from '../../../../core/services/bill.service';
import { SafeUrlPipe } from '../../../../shared/pipes/safe-url.pipe';
@Component({
  selector: 'app-bill-preview',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    SafeUrlPipe
  ],
  templateUrl: './bill-preview.component.html',
  styleUrl: './bill-preview.component.scss'
})
export class BillPreviewComponent implements OnInit, OnDestroy {

  fileUrl: string | null = null;
  loading = true;
  errorMessage = '';
  fileType = '';
  constructor(
    @Inject(MAT_DIALOG_DATA) public data: { billId: number; filename: string },
    private dialogRef: MatDialogRef<BillPreviewComponent>,
    private billService: BillService,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit(): void {
    this.loadFile();
  }

loadFile(): void {
  this.loading = true;
  this.errorMessage = '';

  this.billService.getBillFile(this.data.billId).subscribe({
    next: (blob: Blob) => {

      console.log('Received blob:', blob);
      console.log('Blob size:', blob.size);
      console.log('Blob type:', blob.type);

      if (blob.size === 0) {
        this.errorMessage = 'The uploaded file is empty.';
        this.loading = false;
        this.cdr.markForCheck();
        return;
      }

      this.fileUrl = URL.createObjectURL(blob);

      this.fileType = blob.type;

      this.loading = false;
      this.cdr.markForCheck();
    },
    error: (error) => {
      console.error('Error loading bill file:', error);
      this.errorMessage = 'Unable to load the bill document.';
      this.loading = false;
      this.cdr.markForCheck();
    }
  });
}

  close(): void {
    this.dialogRef.close();
  }

  ngOnDestroy(): void {
    if (this.fileUrl) {
      URL.revokeObjectURL(this.fileUrl);
    }
  }
}