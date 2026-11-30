package com.smartgrocery.user;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface OAuthAccountRepository extends JpaRepository<OAuthAccount, Long> {
    Optional<OAuthAccount> findByProviderAndProviderSubject(String provider, String providerSubject);
    Optional<OAuthAccount> findByUserAndProvider(User user, String provider);
}
