
import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import {
  FormBuilder,
  FormGroup,
  Validators,
  ReactiveFormsModule
} from '@angular/forms';
import { ActivatedRoute,Router } from '@angular/router';

import { VendorService } from '../../../../core/services/vendor.service';
import { VendorRequest } from '../../../../models/vendor-request.model';

@Component({
  selector: 'app-vendor-form',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './vendor-form.component.html',
  styleUrl: './vendor-form.component.scss'
})
export class VendorFormComponent {

  vendorForm: FormGroup;
  loading = false;
  errorMessage = '';
  successMessage = '';
  vendorId: number | null = null;
isEditMode = false;
  constructor(
    private fb: FormBuilder,
    private vendorService: VendorService,
    private router: Router,
    private route: ActivatedRoute
  ) {

    this.vendorForm = this.fb.group({
      vendorName: ['', [
        Validators.required,
        Validators.maxLength(150)
      ]],

      gstNumber: ['', [
        Validators.pattern(
          /^$|^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/
        )
      ]],

      phone: ['', [
        Validators.pattern(/^[+0-9() -]{7,20}$/)
      ]],

      address: ['', Validators.maxLength(500)],

      place: ['', Validators.maxLength(100)]
    });
  }
  ngOnInit(): void {

  const id = this.route.snapshot.paramMap.get('id');

  if (id) {
    this.vendorId = Number(id);
    this.isEditMode = true;

    this.loadVendor(this.vendorId);
  }
}
loadVendor(id: number): void {

  this.loading = true;

  this.vendorService.getVendorById(id).subscribe({

    next: (vendor) => {

      this.vendorForm.patchValue({
        vendorName: vendor.vendorName,
        gstNumber: vendor.gstNumber || '',
        phone: vendor.phone || '',
        address: vendor.address || '',
        place: vendor.place || ''
      });

      this.loading = false;
    },

    error: (error) => {

      console.error('Unable to load vendor:', error);

      this.errorMessage = 'Unable to load vendor details.';
      this.loading = false;
    }
  });
}
  
saveVendor(): void {

  if (this.vendorForm.invalid) {
    this.vendorForm.markAllAsTouched();
    return;
  }

  this.loading = true;
  this.errorMessage = '';

  const request: VendorRequest = this.vendorForm.getRawValue();

  const saveRequest = this.isEditMode && this.vendorId !== null
    ? this.vendorService.updateVendor(this.vendorId, request)
    : this.vendorService.createVendor(request);

  saveRequest.subscribe({

    next: (response) => {

      console.log('Vendor saved:', response);

      this.loading = false;
      this.router.navigate(['/vendors']);
    },

    error: (error) => {

      console.error('Error saving vendor:', error);

      this.loading = false;

      this.errorMessage =
        error.error?.message || 'Unable to save vendor.';
    }
  });
}


  cancel(): void {
    this.router.navigate(['/vendors']);
  }
}
