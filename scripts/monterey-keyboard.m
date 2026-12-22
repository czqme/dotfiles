#import <Foundation/Foundation.h>
#import <IOKit/hid/IOHIDManager.h>

// Monterey's Modifier Keys pane uses vendor and product IDs for this preference.
static int restoreCapsLock(void) {
    IOHIDManagerRef manager = IOHIDManagerCreate(kCFAllocatorDefault, kIOHIDOptionsTypeNone);
    if (!manager) return EXIT_FAILURE;
    IOHIDManagerSetDeviceMatching(manager, (__bridge CFDictionaryRef)@{
        @"DeviceUsagePage": @(kHIDPage_GenericDesktop),
        @"DeviceUsage": @(kHIDUsage_GD_Keyboard),
    });
    NSSet *devices = CFBridgingRelease(IOHIDManagerCopyDevices(manager));
    NSMutableSet<NSString *> *keys = [NSMutableSet set];
    for (id entry in devices) {
        IOHIDDeviceRef device = (__bridge IOHIDDeviceRef)entry;
        NSNumber *vendor = (__bridge NSNumber *)IOHIDDeviceGetProperty(device, CFSTR(kIOHIDVendorIDKey));
        NSNumber *product = (__bridge NSNumber *)IOHIDDeviceGetProperty(device, CFSTR(kIOHIDProductIDKey));
        NSString *name = (__bridge NSString *)IOHIDDeviceGetProperty(device, CFSTR(kIOHIDProductKey));
        id builtIn = (__bridge id)IOHIDDeviceGetProperty(device, CFSTR("Built-In"));
        BOOL reportsBuiltIn = [builtIn isKindOfClass:[NSNumber class]] && [builtIn boolValue];
        if (vendor.intValue == 1452 && product.intValue > 0 &&
            (reportsBuiltIn || [name hasPrefix:@"Apple Internal Keyboard"])) {
            [keys addObject:[NSString stringWithFormat:@"com.apple.keyboard.modifiermapping.%@-%@-0", vendor, product]];
        }
    }
    CFRelease(manager);
    if (keys.count != 1) {
        fprintf(stderr, "Could not uniquely identify the built-in Apple keyboard. Skipped Caps Lock mapping.\n");
        return EXIT_FAILURE;
    }

    CFStringRef key = (__bridge CFStringRef)keys.anyObject;
    id existing = CFBridgingRelease(CFPreferencesCopyValue(key, kCFPreferencesAnyApplication,
                                                            kCFPreferencesCurrentUser, kCFPreferencesCurrentHost));
    if (!existing) {
        existing = CFBridgingRelease(CFPreferencesCopyValue(key, kCFPreferencesAnyApplication,
                                                           kCFPreferencesCurrentUser, kCFPreferencesAnyHost));
    }
    if (existing && ![existing isKindOfClass:[NSArray class]]) {
        fprintf(stderr, "Unexpected modifier preferences. Skipped Caps Lock mapping.\n");
        return EXIT_FAILURE;
    }

    NSString *const source = @"HIDKeyboardModifierMappingSrc";
    NSString *const destination = @"HIDKeyboardModifierMappingDst";
    NSNumber *const capsLock = @(0x700000039ULL);
    NSNumber *const rightControl = @(0x7000000e4ULL);
    NSMutableArray *mapping = [NSMutableArray array];
    for (id pair in existing) {
        if (![pair isKindOfClass:[NSDictionary class]] || ![pair[source] isEqual:capsLock]) {
            [mapping addObject:pair];
        }
    }
    [mapping addObject:@{source: capsLock, destination: rightControl}];
    if ([existing isEqual:mapping]) return EXIT_SUCCESS;
    CFPreferencesSetValue(key, (__bridge CFArrayRef)mapping, kCFPreferencesAnyApplication,
                         kCFPreferencesCurrentUser, kCFPreferencesCurrentHost);
    if (!CFPreferencesSynchronize(kCFPreferencesAnyApplication, kCFPreferencesCurrentUser,
                                  kCFPreferencesCurrentHost)) {
        fprintf(stderr, "Could not save Caps Lock mapping.\n");
        return EXIT_FAILURE;
    }
    puts("Built-in Caps Lock mapped to Right Control. Log out and back in if it has not taken effect.");
    return EXIT_SUCCESS;
}

int main(void) {
    @autoreleasepool {
        return restoreCapsLock();
    }
}
