import {
  AfterViewInit,
  Directive,
  ElementRef,
  HostBinding,
  HostListener,
  Input,
  NgZone,
  OnDestroy,
  inject,
} from '@angular/core';

@Directive({
  selector: '[appScrollableTicker]',
  standalone: true,
})
export class ScrollableTickerDirective implements AfterViewInit, OnDestroy {
  private readonly el = inject(ElementRef<HTMLElement>);
  private readonly ngZone = inject(NgZone);

  /** Whether to auto-advance ticker when user is not actively interacting */
  @Input() autoMarquee: boolean = true;
  /** Speed of auto-scroll in pixels per second */
  @Input() marqueeSpeed: number = 32;

  @HostBinding('class.overflow-x-auto') readonly overflowClass = true;
  @HostBinding('class.whitespace-nowrap') readonly nowrapClass = true;
  @HostBinding('class.flex') readonly flexClass = true;
  @HostBinding('class.items-center') readonly itemsCenterClass = true;
  @HostBinding('class.select-none') readonly selectNoneClass = true;
  @HostBinding('class.cursor-grab') readonly cursorGrabClass = true;
  @HostBinding('class.no-scrollbar') readonly noScrollbarClass = true;
  @HostBinding('class.cursor-grabbing') isGrabbing = false;

  private isDown = false;
  private isHovered = false;
  private isTouching = false;
  private startX = 0;
  private startScrollLeft = 0;
  private hasMoved = false;

  private animationFrameId: number | null = null;
  private resumeTimer: ReturnType<typeof setTimeout> | null = null;
  private lastFrameTime: number = 0;

  ngAfterViewInit(): void {
    const nativeEl = this.el.nativeElement;
    // Set base container styling
    nativeEl.style.webkitOverflowScrolling = 'touch';
    nativeEl.style.scrollBehavior = 'smooth';

    if (this.autoMarquee) {
      this.startMarqueeLoop();
    }
  }

  ngOnDestroy(): void {
    this.stopMarqueeLoop();
    if (this.resumeTimer) {
      clearTimeout(this.resumeTimer);
    }
  }

  // --- Mouse Drag-To-Scroll ---

  @HostListener('mousedown', ['$event'])
  onMouseDown(e: MouseEvent): void {
    // Only respond to primary mouse button
    if (e.button !== 0) return;

    this.isDown = true;
    this.hasMoved = false;
    this.startX = e.pageX - this.el.nativeElement.offsetLeft;
    this.startScrollLeft = this.el.nativeElement.scrollLeft;

    // Remove smooth scrolling during active dragging for immediate 1:1 response
    this.el.nativeElement.style.scrollBehavior = 'auto';
    this.pauseMarquee();
  }

  @HostListener('window:mousemove', ['$event'])
  onMouseMove(e: MouseEvent): void {
    if (!this.isDown) return;

    e.preventDefault();
    const x = e.pageX - this.el.nativeElement.offsetLeft;
    const walk = (x - this.startX) * 1.35; // Responsive drag sensitivity

    if (Math.abs(walk) > 4) {
      this.hasMoved = true;
      this.isGrabbing = true;
    }

    this.el.nativeElement.scrollLeft = this.startScrollLeft - walk;
  }

  @HostListener('window:mouseup')
  onMouseUp(): void {
    if (!this.isDown) return;

    this.isDown = false;
    this.isGrabbing = false;
    this.el.nativeElement.style.scrollBehavior = 'smooth';

    // Resume marquee after 2-second user idle
    this.scheduleResumeMarquee(2000);
  }

  // --- Hover State ---

  @HostListener('mouseenter')
  onMouseEnter(): void {
    this.isHovered = true;
    this.pauseMarquee();
  }

  @HostListener('mouseleave')
  onMouseLeave(): void {
    this.isHovered = false;
    if (!this.isDown && !this.isTouching) {
      this.scheduleResumeMarquee(1500);
    }
  }

  // --- Touch Gestures (Mobile / Tablet) ---

  @HostListener('touchstart')
  onTouchStart(): void {
    this.isTouching = true;
    this.pauseMarquee();
  }

  @HostListener('touchend')
  onTouchEnd(): void {
    this.isTouching = false;
    this.scheduleResumeMarquee(2500);
  }

  // --- Mouse Wheel Translation (Vertical to Horizontal) ---

  @HostListener('wheel', ['$event'])
  onWheel(e: WheelEvent): void {
    // If vertical scroll wheel is used on the ticker, translate to horizontal scroll
    if (Math.abs(e.deltaY) > Math.abs(e.deltaX) && Math.abs(e.deltaY) > 0) {
      e.preventDefault();
      this.el.nativeElement.scrollLeft += e.deltaY;
      this.pauseMarquee();
      this.scheduleResumeMarquee(2000);
    }
  }

  // --- Smooth Marquee Loop Engine ---

  private startMarqueeLoop(): void {
    this.ngZone.runOutsideAngular(() => {
      this.lastFrameTime = performance.now();
      const tick = (now: number) => {
        const delta = (now - this.lastFrameTime) / 1000;
        this.lastFrameTime = now;

        if (!this.isDown && !this.isHovered && !this.isTouching) {
          const el = this.el.nativeElement;
          const maxScroll = el.scrollWidth - el.clientWidth;

          if (maxScroll > 10) {
            const nextScroll = el.scrollLeft + this.marqueeSpeed * delta;
            if (nextScroll >= maxScroll - 1) {
              // Seamless reset or loop
              el.scrollLeft = 0;
            } else {
              el.scrollLeft = nextScroll;
            }
          }
        }

        this.animationFrameId = requestAnimationFrame(tick);
      };

      this.animationFrameId = requestAnimationFrame(tick);
    });
  }

  private stopMarqueeLoop(): void {
    if (this.animationFrameId !== null) {
      cancelAnimationFrame(this.animationFrameId);
      this.animationFrameId = null;
    }
  }

  private pauseMarquee(): void {
    if (this.resumeTimer) {
      clearTimeout(this.resumeTimer);
      this.resumeTimer = null;
    }
  }

  private scheduleResumeMarquee(delayMs: number): void {
    if (!this.autoMarquee) return;
    if (this.resumeTimer) {
      clearTimeout(this.resumeTimer);
    }
    this.resumeTimer = setTimeout(() => {
      if (!this.isDown && !this.isHovered && !this.isTouching) {
        this.lastFrameTime = performance.now();
      }
    }, delayMs);
  }
}
