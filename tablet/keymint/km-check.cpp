// SPDX-License-Identifier: Apache-2.0
// Test Android 17's unmodified KeyMint compatibility implementation with a
// real Samsung HIDL instance. Only the key created by this invocation is used.
#include "km_compat.h"
#include <keymint_support/authorization_set.h>
#include <sys/random.h>
#include <openssl/mem.h>

namespace mint = aidl::android::hardware::security::keymint;
namespace hidlkm = android::hardware::keymaster;
using Bytes = std::vector<uint8_t>;

static const char* roundtrip(IKeyMintDevice& device, const KeyCreationResult& key) {
    using namespace mint;
    bool hardware = false;
    for (const auto& entry : key.keyCharacteristics) {
        if (entry.securityLevel != SecurityLevel::TRUSTED_ENVIRONMENT) continue;
        AuthorizationSet attrs(entry.authorizations);
        hardware = attrs.GetTagValue(TAG_ALGORITHM) == Algorithm::HMAC &&
                   attrs.GetTagValue(TAG_ORIGIN) == KeyOrigin::GENERATED &&
                   attrs.GetTagValue(TAG_KEY_SIZE) == 256;
    }
    if (!hardware) return "kmattrs";
    Bytes data(32), signature, result;
    if (getrandom(data.data(), data.size(), 0) != 32) return "rngsource";
    auto signParams = AuthorizationSetBuilder().Authorization(TAG_DIGEST, Digest::SHA_2_256)
            .Authorization(TAG_MAC_LENGTH, 256).vector_data();
    BeginResult sign;
    if (!device.begin(KeyPurpose::SIGN, key.keyBlob, signParams, {}, &sign).isOk() ||
        !sign.operation) return "kmsignbegin";
    if (!sign.operation->finish(data, {}, {}, {}, {}, &signature).isOk() ||
        signature.size() != 32) return "kmsign";
    auto verifyParams = AuthorizationSetBuilder().Authorization(TAG_DIGEST, Digest::SHA_2_256).vector_data();
    BeginResult verify;
    if (!device.begin(KeyPurpose::VERIFY, key.keyBlob, verifyParams, {}, &verify).isOk() ||
        !verify.operation) return "kmverifybegin";
    if (!verify.operation->finish(data, signature, {}, {}, {}, &result).isOk())
        return "kmverify";
    return "kmverified";
}

extern "C" const char* t540_keymint_check(hidlkm::V4_0::IKeymasterDevice* raw) {
    using namespace mint;
    if (!raw) return "badlevel";
    android::sp<hidlkm::V4_0::IKeymasterDevice> hidl(raw);
    auto backend = android::sp<hidlkm::V4_1::support::Keymaster4>::make(hidl, "default");
    auto device = ndk::SharedRefBase::make<KeyMintDevice>(backend, SecurityLevel::TRUSTED_ENVIRONMENT);
    KeyMintHardwareInfo info;
    if (!device->getHardwareInfo(&info).isOk() || info.securityLevel != SecurityLevel::TRUSTED_ENVIRONMENT ||
        info.versionNumber != 40) return "badlevel";
    auto params = AuthorizationSetBuilder().HmacKey(256)
            .Authorization(TAG_DIGEST, Digest::SHA_2_256).Authorization(TAG_MIN_MAC_LENGTH, 256)
            .Authorization(TAG_NO_AUTH_REQUIRED).vector_data();
    KeyCreationResult key;
    if (!device->generateKey(params, {}, &key).isOk() || key.keyBlob.empty()) return "kmgenerate";
    const char* result = roundtrip(*device, key);
    auto removed = device->deleteKey(key.keyBlob);
    OPENSSL_cleanse(key.keyBlob.data(), key.keyBlob.size());
    static std::string outcome;
    outcome = result;
    if (!removed.isOk())
        outcome += removed.getServiceSpecificError() ==
            static_cast<int>(mint::ErrorCode::UNIMPLEMENTED) ? "nodelete" : "deletefailed";
    if (std::string(result) != "kmverified") return outcome.c_str();

    auto shared = ndk::SharedRefBase::make<SharedSecret>(backend);
    SharedSecretParameters parameters;
    auto status = shared->getSharedSecretParameters(&parameters);
    int sharedError = status.isOk() ? 0 : status.getServiceSpecificError();
    if (status.isOk() && (parameters.nonce.size() != 32 ||
        (!parameters.seed.empty() && parameters.seed.size() != 32))) sharedError = -1000;
    if (sharedError == 0) {
        Bytes check;
        auto computed = shared->computeSharedSecret({parameters}, &check);
        sharedError = computed.isOk() ? 0 : computed.getServiceSpecificError();
        if (computed.isOk() && check.size() != 32) sharedError = -1001;
        if (!check.empty()) OPENSSL_cleanse(check.data(), check.size());
    }
    if (!parameters.seed.empty()) OPENSSL_cleanse(parameters.seed.data(), parameters.seed.size());
    if (!parameters.nonce.empty()) OPENSSL_cleanse(parameters.nonce.data(), parameters.nonce.size());
    auto clock = ndk::SharedRefBase::make<SecureClock>(backend);
    int64_t challenge;
    int clockError = -1002;
    if (getrandom(&challenge, sizeof(challenge), 0) == sizeof(challenge)) {
        challenge &= INT64_MAX;
        TimeStampToken token;
        auto stamp = clock->generateTimeStamp(challenge, &token);
        clockError = stamp.isOk() ? 0 : stamp.getServiceSpecificError();
        if (stamp.isOk() && (token.challenge != challenge || token.mac.size() != 32))
            clockError = -1001;
        if (!token.mac.empty()) OPENSSL_cleanse(token.mac.data(), token.mac.size());
    }
    outcome += "-shared" + std::to_string(sharedError) + "-clock" + std::to_string(clockError);
    return outcome.c_str();
}
