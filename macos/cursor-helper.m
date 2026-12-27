// Isolate the optional, undocumented macOS cursor APIs from the Qt process.
// stdin and stdout are property lists. No privileges or system file edits.
#import <AppKit/AppKit.h>
#import <dlfcn.h>

typedef int (*Connection)(void);
typedef CGError (*CopyNamed)(int, const char *, CGSize *, CGPoint *, NSUInteger *,
                             CGFloat *, CFArrayRef *);
typedef CGError (*CopyNumbered)(int, int, CFArrayRef *, CGSize *, CGPoint *,
                                NSUInteger *, CGFloat *);
typedef CGError (*Register)(int, const char *, bool, bool, CGSize, CGPoint,
                            NSUInteger, CGFloat, CFArrayRef, int *);

static CopyNamed readName;
static CopyNumbered readNumber;
static Register registerImages;
static int connection;

static NSDictionary *snapshot(NSString *name) {
    CGSize size = CGSizeZero;
    CGPoint point = CGPointZero;
    NSUInteger frames = 0;
    CGFloat delay = 0;
    CFArrayRef images = NULL;
    CGError error;
    if ([name hasPrefix:@"com.apple.cursor."] && readNumber) {
        error = readNumber(connection, name.pathExtension.intValue, &images, &size,
                           &point, &frames, &delay);
    } else {
        error = readName(connection, name.UTF8String, &size, &point, &frames, &delay, &images);
    }
    NSArray *result = CFBridgingRelease(images);
    if (error || !result.count || size.width <= 0 || size.height <= 0) return nil;
    NSMutableArray *reps = [NSMutableArray array];
    for (id item in result) {
        if (CFGetTypeID((__bridge CFTypeRef)item) != CGImageGetTypeID()) return nil;
        NSBitmapImageRep *bitmap = [[NSBitmapImageRep alloc] initWithCGImage:(__bridge CGImageRef)item];
        NSData *png = [bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
        if (!png) return nil;
        [reps addObject:png];
    }
    return @{@"PointsWide": @(size.width), @"PointsHigh": @(size.height),
             @"FrameCount": @(MAX(1, frames)), @"FrameDuration": @(delay),
             @"HotSpotX": @(point.x), @"HotSpotY": @(point.y), @"Representations": reps};
}

static BOOL install(NSString *name, NSDictionary *entry) {
    CGSize size = CGSizeMake([entry[@"PointsWide"] doubleValue], [entry[@"PointsHigh"] doubleValue]);
    CGPoint point = CGPointMake([entry[@"HotSpotX"] doubleValue], [entry[@"HotSpotY"] doubleValue]);
    NSUInteger frames = [entry[@"FrameCount"] unsignedIntegerValue];
    CGFloat delay = [entry[@"FrameDuration"] doubleValue];
    NSMutableArray *images = [NSMutableArray array];
    for (NSData *png in entry[@"Representations"]) {
        NSBitmapImageRep *bitmap = [[NSBitmapImageRep alloc] initWithData:png];
        if (!bitmap.CGImage) return NO;
        [images addObject:(__bridge id)bitmap.CGImage];
    }
    if (!images.count || !frames || size.width <= 0 || size.height <= 0) return NO;
    int seed = 0;
    if (registerImages(connection, name.UTF8String, true, true, size, point,
                       frames, delay, (__bridge CFArrayRef)images, &seed)) return NO;
    // Success alone is unreliable on Tahoe. Read the registered geometry back.
    NSDictionary *actual = snapshot(name);
    if (!actual) return NO;
    for (NSString *key in @[@"PointsWide", @"PointsHigh", @"HotSpotX", @"HotSpotY", @"FrameCount"]) {
        if (![actual[key] isEqualToNumber:entry[key]]) return NO;
    }
    return YES;
}

int main(int argc, const char **argv) {
    @autoreleasepool {
        if (argc != 2) return 2;
        BOOL write = strcmp(argv[1], "install") == 0;
        if (!write && strcmp(argv[1], "snapshot")) return 2;
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
        Connection connect = (Connection)dlsym(RTLD_DEFAULT, "CGSMainConnectionID");
        readName = (CopyNamed)dlsym(RTLD_DEFAULT, "CGSCopyRegisteredCursorImages");
        readNumber = (CopyNumbered)dlsym(RTLD_DEFAULT, "CoreCursorCopyImages");
        registerImages = (Register)dlsym(RTLD_DEFAULT, "CGSRegisterCursorWithImages");
        if (!connect || !readName || !registerImages) return 3;
        connection = connect();
        NSData *data = [NSFileHandle.fileHandleWithStandardInput readDataToEndOfFile];
        id input = [NSPropertyListSerialization propertyListWithData:data options:0 format:NULL error:NULL];
        if (![input isKindOfClass:(write ? NSDictionary.class : NSArray.class)]) return 4;
        NSMutableDictionary *results = [NSMutableDictionary dictionary];
        NSSet *allowed = [NSSet setWithArray:@[
            @"com.apple.coregraphics.Arrow", @"com.apple.coregraphics.ArrowS",
            @"com.apple.coregraphics.IBeam", @"com.apple.coregraphics.IBeamS",
            @"com.apple.coregraphics.Move", @"com.apple.coregraphics.Wait",
            @"com.apple.cursor.3", @"com.apple.cursor.4", @"com.apple.cursor.7", @"com.apple.cursor.13"
        ]];
        for (NSString *name in input) {
            if (![allowed containsObject:name]) return 5;
            if (write) {
                if (install(name, input[name])) results[name] = @YES;
            } else {
                results[name] = snapshot(name);
            }
        }
        NSData *output = [NSPropertyListSerialization dataWithPropertyList:results
            format:NSPropertyListBinaryFormat_v1_0 options:0 error:NULL];
        if (!output) return 6;
        [NSFileHandle.fileHandleWithStandardOutput writeData:output];
        return 0;
    }
}
