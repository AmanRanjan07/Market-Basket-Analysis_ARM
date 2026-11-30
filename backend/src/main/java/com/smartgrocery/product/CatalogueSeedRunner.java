package com.smartgrocery.product;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.stereotype.Component;

@Slf4j
@Component
@RequiredArgsConstructor
public class CatalogueSeedRunner implements ApplicationRunner {

    private final CatalogueSeederService seederService;

    @Value("${app.catalogue.seed-on-startup:false}")
    private boolean seedOnStartup;

    @Override
    public void run(ApplicationArguments args) {
        if (!seedOnStartup) {
            log.debug("Automatic catalogue seeding on startup is disabled.");
            return;
        }
        seederService.seedDefaultCatalogue(false);
    }
}
