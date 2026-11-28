// The standalone Fcitx build supplies a subset of Mozc's MacUtil.
#import <Foundation/Foundation.h>
#include "base/mac/mac_util.h"

std::string mozc::MacUtil::GetApplicationSupportDirectory() {
  @autoreleasepool {
    NSURL *url = [[NSFileManager.defaultManager URLsForDirectory:NSApplicationSupportDirectory
                                                       inDomains:NSUserDomainMask] firstObject];
    return url ? std::string(url.fileSystemRepresentation) : std::string();
  }
}
