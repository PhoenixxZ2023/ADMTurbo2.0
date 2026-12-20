// Cliente stdio do ensaio local SSH_XHTTP v2. Não é distribuído pelo instalador.
package main

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"encoding/binary"
	"encoding/hex"
	"fmt"
	"io"
	"net/http"
	"os"
	"strconv"
	"time"
)

func forward(c *http.Client, url, sid string) error {
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	call := func(mode string, n uint64, body []byte) (*http.Response, error) {
		req, err := http.NewRequestWithContext(ctx, "POST", url, bytes.NewReader(body))
		if err != nil {
			return nil, err
		}
		req.Header.Set("x-http-sid", sid)
		req.Header.Set("x-http-mode", mode)
		req.Header.Set("x-http-version", "2")
		switch mode {
		case "upload":
			req.Header.Set("x-http-seq", strconv.FormatUint(n, 10))
		case "ack":
			req.Header.Set("x-http-download-ack", strconv.FormatUint(n, 10))
		case "download":
			req.Header.Set("Accept", "text/event-stream")
			req.Header.Set("Accept-Encoding", "identity")
			req.Header.Set("x-http-download-format", "frame")
		}
		res, err := c.Do(req)
		if err == nil && (res.ProtoMajor != 2 || res.StatusCode != 200 || res.Header.Get("x-http-version") != "2") {
			res.Body.Close()
			return nil, fmt.Errorf("%s: protocolo %s, status %d", mode, res.Proto, res.StatusCode)
		}
		return res, err
	}
	done := make(chan error, 2)
	go func() {
		buf := make([]byte, 32768)
		for seq := uint64(0); ; seq++ {
			n, err := os.Stdin.Read(buf)
			if n > 0 {
				res, e := call("upload", seq, buf[:n])
				if e != nil {
					done <- e
					return
				}
				res.Body.Close()
				if res.Header.Get("x-http-ack") != strconv.FormatUint(seq+1, 10) {
					done <- fmt.Errorf("ACK de envio inesperado")
					return
				}
			}
			if err != nil {
				done <- err
				return
			}
			if n == 0 {
				done <- io.ErrNoProgress
				return
			}
		}
	}()
	go func() {
		res, err := call("download", 0, nil)
		if err != nil {
			done <- err
			return
		}
		defer res.Body.Close()
		prefix := make([]byte, 5)
		if _, err = io.ReadFull(res.Body, prefix); err != nil || string(prefix) != ":\r\n\r\n" {
			done <- fmt.Errorf("prefixo de download inválido: %v", err)
			return
		}
		var header [12]byte
		for seq := uint64(0); ; seq++ {
			if _, err = io.ReadFull(res.Body, header[:]); err != nil {
				done <- err
				return
			}
			size := binary.BigEndian.Uint32(header[8:])
			if size > 4<<20 || binary.BigEndian.Uint64(header[:8]) != seq {
				done <- fmt.Errorf("quadro inválido")
				return
			}
			if _, err = io.CopyN(os.Stdout, res.Body, int64(size)); err != nil {
				done <- err
				return
			}
			ack, err := call("ack", seq+1, nil)
			if err != nil {
				done <- err
				return
			}
			ack.Body.Close()
		}
	}()
	return <-done
}

func main() {
	if len(os.Args) != 3 {
		os.Exit(2)
	}
	certificate, err := os.ReadFile(os.Args[2])
	if err != nil {
		panic(err)
	}
	roots := x509.NewCertPool()
	if !roots.AppendCertsFromPEM(certificate) {
		panic("certificado inválido")
	}
	tr := &http.Transport{ForceAttemptHTTP2: true, TLSClientConfig: &tls.Config{
		RootCAs: roots, MinVersion: tls.VersionTLS13,
	}}
	var sid [16]byte
	if _, err = rand.Read(sid[:]); err != nil {
		panic(err)
	}
	if err = forward(&http.Client{Transport: tr}, os.Args[1], hex.EncodeToString(sid[:])); err != nil && err != io.EOF {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
