# Investigate a domain

Find who operates a domain, where it is hosted and how it is connected to other infrastructure.

## When to use it

A website, a phishing link, a newly registered domain or an e-mail sender domain is part of the case.

## Prerequisites

The domain name. For lookups visible to the operator, decide the route first ([Use Tor or a proxy](use-tor-or-proxy.md)).

## Steps

1. **One report.** [IPScope](../reference/tools/ipscope.md) collects DNS over HTTPS, RDAP, crt.sh, RIPEstat, Shodan InternetDB and more in one run:

   ```
   akita tool run ipscope example.com
   akita tool result <job>
   ```

2. **Registration.** [RDAP](../reference/tools/rdap.md) shows status, dates and registrar; the `raw` field holds published contacts:

   ```
   akita tool run rdap example.com
   ```

3. **Subdomains.** [crt.sh](../reference/tools/crtsh.md) and [Puncia](../reference/tools/puncia.md) list names from certificates and passive datasets:

   ```
   akita tool start crtsh example.com
   akita tool run puncia example.com
   ```

4. **Lookalikes.** [SafeCheck](../reference/tools/safecheck.md) (with the CERT Polska warning list) and [dnstwist](../reference/tools/dnstwist.md):

   ```
   akita tool run safecheck example.com
   ```

5. **History.** [TimeLab](../reference/tools/timelab.md) lists archive captures; [Waymore](../reference/tools/waymore.md) collects archived URLs:

   ```
   akita tool run timelab https://example.com
   ```

6. **Network path.** [Traceroute](../reference/tools/traceroute.md) (direct only; the target sees your address).

7. **Pin and analyse.** Pin the domain and its key IP addresses on the Board; open the relation graph in stage 6 or export it:

   ```
   akita pin add domain example.com --ref https://example.com
   akita graph --format graphml -o domain.graphml
   ```

## Expected result

Registration facts, hosting (IP, AS, operator), subdomains, history and lookalikes, each traceable to a run manifest in LogVault.

## When something fails

- crt.sh HTTP 502 or timeout: common; retry later as a background job. IPScope records the error and continues with the other sources.
- Redacted RDAP: expected since the GDPR; look for the operator in page content, certificates (organisation field) and archive captures.
- Cloudflare addresses: the real host is hidden; look at historical DNS in archives, and at MX records and subdomains outside the proxy.
