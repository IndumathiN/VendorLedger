package com.indu.vendor_ledger_backend.ocr.service;

import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;
import java.util.LinkedHashMap;
import java.util.Map;

import javax.imageio.ImageIO;

import org.springframework.stereotype.Service;

@Service
public class InvoiceRegionService {

    public Map<String, File> cropRegions(File inputFile)
            throws IOException {

        BufferedImage image = ImageIO.read(inputFile);

        if (image == null) {
            throw new IOException(
                "Unable to read invoice image."
            );
        }

        int width = image.getWidth();
        int height = image.getHeight();

        Map<String, File> regions = new LinkedHashMap<>();

        try {
            // Header: top 40%
            regions.put(
                "header",
                createCrop(
                    image,
                    0,
                    (int) (height * 0.40)
                )
            );

            // Items: 30% to 78%
            regions.put(
                "items",
                createCrop(
                    image,
                    (int) (height * 0.30),
                    (int) (height * 0.48)
                )
            );

            // Totals: 65% to bottom
            regions.put(
                "totals",
                createCrop(
                    image,
                    (int) (height * 0.65),
                    height - (int) (height * 0.65)
                )
            );

            return regions;

        } catch (IOException | RuntimeException ex) {

            // Clean up files already created if cropping fails.
            for (File region : regions.values()) {
                region.delete();
            }

            throw ex;
        }
    }

    private File createCrop(
            BufferedImage source,
            int y,
            int cropHeight) throws IOException {

        BufferedImage cropped = source.getSubimage(
            0,
            y,
            source.getWidth(),
            cropHeight
        );

        File output = File.createTempFile(
            "invoice-region-",
            ".png"
        );

        boolean written = ImageIO.write(
            cropped,
            "png",
            output
        );

        if (!written) {
            output.delete();
            throw new IOException(
                "Unable to create cropped invoice image."
            );
        }

        return output;
    }
}
