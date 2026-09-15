import { CommonModule, TitleCasePipe } from '@angular/common';
import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { AuthService } from '../../auth/auth-module';

@Component({
  selector: 'app-profile',
  standalone: true,
  imports: [CommonModule, FormsModule, TitleCasePipe],
  templateUrl: './profile.html',
  styleUrls: ['./profile.css'],
})
export class ProfileComponent {
  readonly auth = inject(AuthService);
  name = this.auth.user?.name ?? '';
  email = this.auth.user?.email ?? '';
  password = '';
  savedMessage = '';

  get user() {
    return this.auth.user;
  }

  save(): void {
    const trimmedPassword = this.password.trim();
    this.auth.updateProfile(this.name, this.email, trimmedPassword);
    this.savedMessage = trimmedPassword
      ? 'Profile and account password updated successfully.'
      : 'Profile updated successfully.';
    this.password = '';
  }
}
